import ast
import os
from dataclasses import dataclass
from typing import List, Set, Dict, Optional

@dataclass
class CodeMetrics:
    loc: int
    imports: List[str]
    classes: List[str]
    functions: List[str]
    complexity: int  # Cyclomatic complexity (simplified)
    dependencies: Set[str]  # External modules

class StaticAnalyzer:
    """
    Analyzes Python source code to extract RepoReason metrics:
    - ESV (Effective Sliced Volume): Approximated by LOC.
    - DFI (Dependency Fan-in): Approximated by unique imports.
    """

    def analyze_file(self, file_path: str) -> Optional[CodeMetrics]:
        """Reads a file and returns its metrics."""
        if not os.path.exists(file_path):
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return self.analyze_code(content)
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return None

    def analyze_code(self, code: str) -> CodeMetrics:
        """Parses code string and extracts metrics using AST."""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            # Fallback for invalid code: return basic line count
            return CodeMetrics(
                loc=len(code.splitlines()),
                imports=[], classes=[], functions=[],
                complexity=0, dependencies=set()
            )

        loc = len(code.splitlines())
        imports = []
        classes = []
        functions = []
        dependencies = set()
        complexity = 0

        for node in ast.walk(tree):
            # 1. Imports (Dependency Fan-in)
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
                    dependencies.add(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module)
                    dependencies.add(node.module.split('.')[0])
            
            # 2. Structure (Classes/Functions)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)
            elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                functions.append(node.name)
                # 3. Complexity (Branching)
                complexity += 1 # Base complexity for function
            
            # Branching points for Cyclomatic Complexity
            elif isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1

        return CodeMetrics(
            loc=loc,
            imports=imports,
            classes=classes,
            functions=functions,
            complexity=complexity,
            dependencies=dependencies
        )

# Example Usage
if __name__ == "__main__":
    analyzer = StaticAnalyzer()
    # Self-analysis
    metrics = analyzer.analyze_file(__file__)
    if metrics:
        print(f"LOC: {metrics.loc}")
        print(f"Imports: {metrics.imports}")
        print(f"Complexity: {metrics.complexity}")
