import pytest
import asyncio
import os
import shutil
import json
from unittest.mock import MagicMock, AsyncMock, patch

# Add project root and .core to sys.path
import sys
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(project_root, ".core"))

from services.critic_service import CriticService

# Constants for test data
BAD_CODE_FILENAME = "complex_mess.py"
GOOD_CODE_FILENAME = "test_clean_module.py"
TEST_WORKSPACE = "./tests/temp_workspace"

# --- Test Data Payloads ---

# 1. High Complexity, High Dependencies (Bad)
BAD_CODE_CONTENT = """
import os
import sys
import json
import ast
import subprocess
import shutil
# High dependency fan-in (6 imports > 5)

def complex_function(x):
    # Artificial complexity
    if x > 0:
        if x > 1:
            if x > 2:
                print("Deep nesting")
            elif x < 2:
                print("Branch 2")
        else:
            print("Branch 3")
    for i in range(10):
        if i % 2 == 0:
            if i % 3 == 0:
                print("Mod 6")
    try:
        pass
    except Exception:
        pass
    # ... artificially inflate complexity
"""

# 2. Clean Code (Good)
GOOD_CODE_CONTENT = """
def simple_function(x):
    return x * 2

def test_simple_function():
    assert simple_function(2) == 4
"""

@pytest.fixture
def critic_service():
    if os.path.exists(TEST_WORKSPACE):
        shutil.rmtree(TEST_WORKSPACE)
    os.makedirs(TEST_WORKSPACE)
    
    service = CriticService(work_dir=TEST_WORKSPACE)
    # Mock update_task to capture results
    service.update_task = AsyncMock()
    return service

def test_repo_reason_metrics_rejection(critic_service):
    """
    Gauntlet Step 1: Verify 'Bad Code' triggers RepoReason violations.
    """
    async def run_test():
        # Setup: Write bad code to workspace
        file_path = os.path.join(TEST_WORKSPACE, BAD_CODE_FILENAME)
        with open(file_path, "w") as f:
            f.write(BAD_CODE_CONTENT)
            
        # Create Task
        task = {
            "id": "task-bad-001",
            "metadata": json.dumps({"repo_path": BAD_CODE_FILENAME})
        }
        
        # Execute
        await critic_service.process_task(task)
        
        # Verify
        critic_service.update_task.assert_called()
        call_args = critic_service.update_task.call_args_list[-1] # Last call (completion/fail)
        status, payload = call_args[0][1], call_args[0][2]
        
        print(f"\n[Test] Status: {status}")
        print(f"[Test] Payload: {json.dumps(payload, indent=2)}")
        
        # Assertions
        results = payload.get("review_results", {})
        issues = results.get("issues", [])
        metrics = results.get("metrics", {})
        
        # Check DFI (Dependency Fan-In)
        assert metrics.get("dfi_imports") >= 6, "Should detect > 5 imports"
        
        # Check if a DFI warning issue was created
        dfi_issues = [i for i in issues if "High Dependency Fan-in" in i["message"]]
        assert len(dfi_issues) > 0, "Critic should flag High DFI"
        assert dfi_issues[0]["severity"] == "LOW" # Currently LOW per implementation

    asyncio.run(run_test())

def test_repo_reason_acceptance(critic_service):
    """
    Gauntlet Step 2: Verify 'Good Code' passes with clean metrics.
    """
    async def run_test():
        # Setup: Write good code
        file_path = os.path.join(TEST_WORKSPACE, GOOD_CODE_FILENAME)
        with open(file_path, "w") as f:
            f.write(GOOD_CODE_CONTENT)
            
        # Create Task
        task = {
            "id": "task-good-001",
            "metadata": json.dumps({"repo_path": GOOD_CODE_FILENAME})
        }
        
        # Execute with mocked subprocess to bypass system tool issues
        with patch('services.critic_service.subprocess.run') as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stdout = "All checks passed"
            mock_run.return_value.stderr = ""
            
            await critic_service.process_task(task)
        
        # Verify
        call_args = critic_service.update_task.call_args_list[-1]
        status, payload = call_args[0][1], call_args[0][2]
        
        results = payload.get("review_results", {})
        metrics = results.get("metrics", {})
        
        print(f"[Debug] Payload: {json.dumps(payload, indent=2)}")
        
        assert status == "completed"
        assert metrics.get("complexity") < 5
        assert metrics.get("dfi_imports") == 0
    
    asyncio.run(run_test())
