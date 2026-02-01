import pytest
import requests
import time
import uuid
import json

# Configuration
SERVER_URL = "http://127.0.0.1:8000"

def test_memory_server_health():
    """Verify Memory Server is online."""
    print("Checking Server Health...")
    resp = requests.get(SERVER_URL + "/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "online"
    print("✅ Server Online")

def test_task_lifecycle():
    """
    Integration Test for Hive Cycle (Task Lifecycle):
    1. Create Task (IDLE -> PENDING)
    2. Verify Task (PENDING)
    3. Claim Task (EXECUTING)
    4. Complete Task (REVIEW)
    """
    
    # 1. Create a Task
    task_uuid = str(uuid.uuid4())
    task_payload = {
        "text": f"Integration Test Task {task_uuid}",
        "type": "test",
        "assignee": "test-agent-01",
        "priority": "high",
        "metadata": {"source": "e2e_test"}
    }
    
    print(f"\n[1] Creating Task: {task_payload['text']}")
    resp = requests.post(f"{SERVER_URL}/tasks/create", json=task_payload)
    assert resp.status_code == 200, f"Create failed: {resp.text}"
    task_data = resp.json()
    task_id = task_data["task_id"]
    print(f"✅ Task Created: {task_id}")

    # 2. Verify Task Listed
    print("\n[2] Verifying Task in List...")
    resp = requests.get(f"{SERVER_URL}/tasks/list")
    assert resp.status_code == 200
    tasks = resp.json().get("tasks", [])
    
    target_task = next((t for t in tasks if t["id"] == task_id), None)
    assert target_task is not None
    assert target_task["status"] == "pending"
    print(f"✅ Task Found (Status: {target_task['status']})")

    # 3. Simulate Agent Claiming Task
    print("\n[3] Simulating Agent Claim...")
    claim_resp = requests.post(f"{SERVER_URL}/tasks/claim", json={
        "task_id": task_id,
        "agent_id": "test-agent-01"
    })
    
    assert claim_resp.status_code == 200, f"Claim failed: {claim_resp.text}"
    print("✅ Task Claimed")

    # Verify status changed to in_progress
    task_resp = requests.get(f"{SERVER_URL}/tasks/{task_id}")
    task_obj = task_resp.json()
    assert task_obj["status"] == "in_progress"
    print(f"✅ Task Status Verified: {task_obj['status']}")

    # 4. Update to Review (Simulating Engineer completion)
    print("\n[4] Submitting for Review...")
    update_resp = requests.post(f"{SERVER_URL}/tasks/update", json={
        "task_id": task_id,
        "status": "review",
        "metadata": {"output_path": "test_output.txt"}
    })
    assert update_resp.status_code == 200
    print("✅ Task Submitted for Review")
    
    # 5. Verify Final Status
    print("\n[5] Verifying Final Status...")
    final_resp = requests.get(f"{SERVER_URL}/tasks/{task_id}")
    final_task = final_resp.json()
    assert final_task["status"] == "review"
    print(f"✅ Final Status: {final_task['status']}")

if __name__ == "__main__":
    # Allow running directly
    try:
        test_memory_server_health()
        test_task_lifecycle()
        print("\n🎉 E2E Integration Test Passed!")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\n❌ Tests Failed: {repr(e)}")