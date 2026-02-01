import os
import sys
import subprocess
import shutil
from dataclasses import dataclass, field
from typing import Dict, Any, List, Literal, Optional

# Add the project root, .core, and current directory to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
core_dir = os.path.abspath(os.path.join(current_dir, ".."))
project_root = os.path.abspath(os.path.join(core_dir, ".."))

for d in [project_root, core_dir, current_dir]:
    if d not in sys.path:
        sys.path.insert(0, d)

try:
    from base_service import BaseAgentService
except ImportError:
    try:
        from services.base_service import BaseAgentService
    except ImportError:
        try:
            from .base_service import BaseAgentService
        except (ImportError, ValueError):
            from .core.services.base_service import BaseAgentService

try:
    from .core.lib.static_analysis import StaticAnalyzer, CodeMetrics
except ImportError:
    # Fallback for direct execution
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", "lib"))
    from static_analysis import StaticAnalyzer, CodeMetrics


# --- Review Issue Structure (loki-mode severity gating pattern) ---
@dataclass
class ReviewIssue:
    """Structured issue with severity classification for gated reviews."""
    severity: Literal['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'COSMETIC']
    category: Literal['CODE', 'SECURITY', 'BUSINESS']
    message: str
    file: str = ""
    line: int = 0
    suggested_fix: Optional[str] = None
    
    def blocks(self) -> bool:
        """Returns True if this issue should block the review."""
        return self.severity in ('CRITICAL', 'HIGH', 'MEDIUM')
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "file": self.file,
            "line": self.line,
            "suggested_fix": self.suggested_fix,
            "blocks": self.blocks()
        }


class CriticService(BaseAgentService):
    """
    Critic Service: runs static analysis and calculates RepoReason metrics.
    Listens for 'REVIEW' tasks.
    """
    
    def __init__(self, work_dir: str = "./workspace"):
        super().__init__(agent_id="critic-1", agent_type="critic", capabilities=["code-review", "linting", "testing"])
        self.work_dir = os.path.abspath(work_dir)
        self.analyzer = StaticAnalyzer()
        
    async def process_task(self, task: Dict[str, Any]):
        """Process assigned review task with severity-based gating."""
        print(f"[Critic] Reviewing task: {task.get('id')}")
        
        # 1. Update status to IN_PROGRESS
        await self.update_task(task['id'], "in_progress")
        
        # 2. Perform Review
        try:
            results = self._perform_review(task)
            
            # 3. Severity-based gating (loki-mode pattern)
            issues = results.get("issues", [])
            blocking_issues = [i for i in issues if i.get("blocks", False)]
            
            if blocking_issues:
                # Has CRITICAL/HIGH/MEDIUM issues - BLOCK
                status = "failed"
                print(f"[Critic] BLOCKED: {len(blocking_issues)} blocking issue(s)")
            elif results.get("status") == "pass":
                # No issues or only LOW/COSMETIC - PASS with warnings
                status = "completed"
                non_blocking = [i for i in issues if not i.get("blocks", False)]
                if non_blocking:
                    print(f"[Critic] PASSED with {len(non_blocking)} non-blocking warning(s)")
            else:
                # Legacy fallback for tool failures
                status = "failed"
            
            # 4. Update Status
            await self.update_task(task['id'], status, {"review_results": results})
        except Exception as e:
            await self.update_task(task['id'], "failed", {"error": str(e)})

    def _perform_review(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Internal synchronous review logic with structured issue reporting."""
        # Determine target path
        metadata = task.get("metadata", {})
        if isinstance(metadata, str):
            import json
            try:
                metadata = json.loads(metadata)
            except:
                metadata = {}
                
        repo_path = metadata.get("repo_path", ".")
        full_path = os.path.join(self.work_dir, repo_path)
        
        issues: List[Dict[str, Any]] = []
        results = {
            "lint_score": 0,
            "errors": [],  # Legacy field for backwards compatibility
            "issues": issues,
            "metrics": {},
            "status": "pass"
        }
        
        if not os.path.exists(full_path):
            issue = ReviewIssue(
                severity="CRITICAL",
                category="CODE",
                message=f"Path not found: {full_path}",
                file=full_path
            )
            issues.append(issue.to_dict())
            results["errors"].append(issue.message)
            results["status"] = "failed"
            return results

        # 1. Run Linter (Flake8)
        print(f"[Critic] Running linter on {full_path}...")
        try:
            lint_cmd = ["flake8", full_path, "--count", "--select=E9,F63,F7,F82", "--show-source", "--statistics"]
            process = subprocess.run(lint_cmd, capture_output=True, text=True)
            
            if process.returncode != 0:
                lint_output = process.stderr or process.stdout
                # Flake8 E9/F63/F7/F82 are serious errors - HIGH severity
                issue = ReviewIssue(
                    severity="HIGH",
                    category="CODE",
                    message=f"Lint errors detected: {lint_output[:200]}",
                    file=full_path,
                    suggested_fix="Run 'flake8 --select=E9,F63,F7,F82' to see details"
                )
                issues.append(issue.to_dict())
                results["errors"].append(lint_output)
                results["status"] = "issues_found"
            else:
                results["lint_score"] = 10.0
                
        except FileNotFoundError:
            print("[Critic] Flake8 not found. Skipping linting.")
            issue = ReviewIssue(
                severity="LOW",
                category="CODE",
                message="Flake8 not installed - linting skipped",
                suggested_fix="pip install flake8"
            )
            issues.append(issue.to_dict())
            results["errors"].append("Flake8 not installed")

        # 2. RepoReason Metrics (AST Analysis)
        print(f"[Critic] Calculating metrics for {full_path}...")
        if os.path.isfile(full_path) and full_path.endswith('.py'):
            metrics = self._calculate_metrics(full_path, issues)
            results["metrics"] = metrics
        elif os.path.isdir(full_path):
            # Aggregate metrics for directory
            total_metrics = {"loc": 0, "complexity": 0, "files_scanned": 0}
            for root, _, files in os.walk(full_path):
                if 'tests' in root or '__pycache__' in root:
                    continue
                for file in files:
                    if file.endswith('.py'):
                        f_path = os.path.join(root, file)
                        m = self._calculate_metrics(f_path, issues)
                        total_metrics["loc"] += m.get("esv_loc", 0)
                        total_metrics["complexity"] += m.get("complexity", 0)
                        total_metrics["files_scanned"] += 1
            results["metrics"] = total_metrics

        # 3. Run Tests (Pytest)
        print(f"[Critic] Running tests on {full_path}...")
        try:
            test_cmd = ["pytest", full_path, "-q"]
            process = subprocess.run(test_cmd, capture_output=True, text=True)
            
            results["test_output"] = process.stdout
            if process.returncode != 0:
                # Test failures are CRITICAL
                issue = ReviewIssue(
                    severity="CRITICAL",
                    category="CODE",
                    message=f"Tests failed: {process.stdout[:200]}",
                    file=full_path,
                    suggested_fix="Run 'pytest' to see details"
                )
                issues.append(issue.to_dict())
                results["status"] = "tests_failed"
        except FileNotFoundError:
            print("[Critic] Pytest not found. Skipping tests.")
            issue = ReviewIssue(
                severity="LOW",
                category="CODE",
                message="Pytest not installed - testing skipped",
                suggested_fix="pip install pytest"
            )
            issues.append(issue.to_dict())
             
        return results

    def _calculate_metrics(self, file_path: str, issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculates RepoReason metrics and appends issues."""
        metrics_data = {}
        analysis = self.analyzer.analyze_file(file_path)
        
        if analysis:
            # 1. ESV (Effective Sliced Volume) - approximated by LOC
            metrics_data["esv_loc"] = analysis.loc
            if analysis.loc > 2000:
                issue = ReviewIssue(
                    severity="MEDIUM",
                    category="CODE",
                    message=f"Context Overload: File {os.path.basename(file_path)} has {analysis.loc} LOC (> 2000).",
                    file=file_path,
                    suggested_fix="Refactor into smaller modules."
                )
                issues.append(issue.to_dict())

            # 2. DFI (Dependency Fan-in) - approximated by unique imports
            metrics_data["dfi_imports"] = len(analysis.dependencies)
            if len(analysis.dependencies) > 5:
                # Warning only
                issue = ReviewIssue(
                    severity="LOW",
                    category="CODE",
                    message=f"High Dependency Fan-in: {len(analysis.dependencies)} external imports.",
                    file=file_path,
                    suggested_fix="Review dependencies for tighter coupling."
                )
                issues.append(issue.to_dict())
                
            # 3. Complexity
            metrics_data["complexity"] = analysis.complexity
            if analysis.complexity > 20:
                 issue = ReviewIssue(
                    severity="MEDIUM",
                    category="CODE",
                    message=f"High Cyclomatic Complexity: {analysis.complexity} (> 20).",
                    file=file_path,
                    suggested_fix="Simplify logic or break down functions."
                )
                 issues.append(issue.to_dict())
        
        return metrics_data

# Expose a standalone entry point if needed
if __name__ == "__main__":
    import asyncio
    service = CriticService()
    asyncio.run(service.start())