import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_contract(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_start_and_state_contract(client):
    response = client.post("/api/investigations/start", json={"hypothesis": "未来 30 天内是否会发生直接军事打击？", "window_days": 30})
    assert response.status_code == 200
    thread_id = response.json()["thread_id"]
    state = client.get(f"/api/investigations/{thread_id}/state")
    assert state.status_code == 200
    assert state.json()["stage"] in {"starting", "hitl"}


def test_approve_requires_stock_and_trigger(client):
    response = client.post("/api/investigations/start", json={"hypothesis": "测试一个足够长的研判议题"})
    thread_id = response.json()["thread_id"]
    tree = {"hypothesis": "测试一个足够长的研判议题", "window_days": 30, "indicators": []}
    approval = client.post(f"/api/investigations/{thread_id}/approve-tree", json=tree)
    assert approval.status_code in {409, 422}
