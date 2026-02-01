"""
Integration Test for Hive Gateway (Phase 7)
===========================================
Verifies the 'Direct Connect' Kiro integration by simulating
an external Kiro subagent request to the Memory Server.
"""

import pytest
import requests
import time
import subprocess
import sys
import os
import signal
import json

# Configuration
SERVER_URL = "http://127.0.0.1:8000"
SERVER_SCRIPT = ".core/services/memory_server.py"

@pytest.fixture(scope="module")
def memory_server():
    """
    Pytest fixture to launch Memory Server for the duration of the test module.
    """
    print(f"\n[Setup] Launching Memory Server: {SERVER_SCRIPT}")
    
    # Start server process
    proc = subprocess.Popen(
        [sys.executable, SERVER_SCRIPT],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=os.getcwd(),
        env=os.environ.copy()
    )
    
    # Wait for health check
    max_retries = 120
    for i in range(max_retries):
        try:
            resp = requests.get(f"{SERVER_URL}/")
            if resp.status_code == 200:
                print("\n[Setup] Server is online!")
                break
        except requests.ConnectionError:
            time.sleep(1)
            print(".", end="", flush=True)
    else:
        # Failed to start
        proc.kill()
        stdout, stderr = proc.communicate()
        print(f"\n[Error] Server failed to start.\nStdout: {stdout.decode()}\nStderr: {stderr.decode()}")
        pytest.fail("Memory Server failed to start")

    yield proc

    # Teardown
    print("\n[Teardown] Stopping Memory Server...")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutError:
        proc.kill()

def test_kiro_gateway_flow(memory_server):
    """
    Test the Kiro -> Hive -> Kiro flow.
    1. Send Kiro-formatted JSON to /gateway/kiro/task
    2. Verify Hive translates it to a Task
    3. Verify correct Assignee and Metadata
    """
    
    # 1. Define Kiro Payload (Research Task)
    kiro_payload = {
        "task_id": "kiro-subagent-001",
        "description": "Research the latest advancements in solid-state batteries.",
        "context": {"priority": "urgent", "domain": "science"},
        "priority": "high",
        "metadata": {
            "source_plugin": "kiro-ide",
            "callback_url": "http://localhost:9999/callback"
        }
    }
    
    print(f"\n[Test] Sending Kiro Payload to {SERVER_URL}/gateway/kiro/task")
    
    # 2. Send Request
    resp = requests.post(f"{SERVER_URL}/gateway/kiro/task", json=kiro_payload)
    
    # 3. Assert Gateway Response
    assert resp.status_code == 200, f"Gateway rejected request: {resp.text}"
    data = resp.json()
    assert data["success"] is True
    assert "task_id" in data
    hive_task_id = data["task_id"]
    print(f"[Test] Gateway accepted. Hive Task ID: {hive_task_id}")
    
    # 4. Verify Hive Internal State
    # Check that the task was actually created in the DB with correct fields
    task_resp = requests.get(f"{SERVER_URL}/tasks/{hive_task_id}")
    assert task_resp.status_code == 200
    task = task_resp.json()
    
    # Assert Translations
    print(f"[Test] Verifying Task Translation...")
    assert task["text"] == kiro_payload["description"]
    # "Research" keyword should trigger 'scout-1' assignment (logic in KiroAdapter)
    assert task["assignee"] == "scout-1" 
    assert task["priority"] == "high"
    
    # Assert Metadata Injection
    meta = task["metadata"]
    if isinstance(meta, str):
        meta = json.loads(meta)
        
    assert meta.get("kiro_task_id") == "kiro-subagent-001"
    assert meta.get("gateway_adapter") == "kiro-direct"
    
    print("[Test] ✅ All assertions passed!")

if __name__ == "__main__":
    # Allow running directly for quick check
    try:
        # Simple manual run without pytest fixture magic if run as script
        # Assuming server is already running for manual test
        test_kiro_gateway_flow(None) 
    except Exception as e:
        print(f"Test failed: {e}")
        print("Note: If running directly, ensure server is active on port 8000.")