import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Give each test its own empty database, so tests cannot affect each other."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_reports_database_failure(client, monkeypatch):
    def broken():
        raise sqlite3.OperationalError("disk gone")

    monkeypatch.setattr(database, "ping", broken)
    assert client.get("/health").status_code == 503


def test_create_then_get_and_list(client):
    created = client.post("/tasks", json={"title": "Write report", "description": "ESOF401"})
    assert created.status_code == 201
    task = created.json()
    assert task["completed"] is False
    assert task["created_at"]
    assert client.get(f"/tasks/{task['id']}").json() == task
    assert client.get("/tasks").json() == [task]


def test_update(client):
    task = client.post("/tasks", json={"title": "Old"}).json()
    response = client.put(
        f"/tasks/{task['id']}",
        json={"title": "New", "description": "changed", "completed": True},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "New"
    assert response.json()["completed"] is True
    assert response.json()["created_at"] == task["created_at"]


def test_delete(client):
    task = client.post("/tasks", json={"title": "Temporary"}).json()
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert client.get(f"/tasks/{task['id']}").status_code == 404


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_missing_task_returns_404(client, method):
    body = {"json": {"title": "x", "description": "", "completed": False}} if method == "put" else {}
    assert client.request(method, "/tasks/999", **body).status_code == 404


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "   "}])
def test_invalid_task_returns_422(client, body):
    assert client.post("/tasks", json=body).status_code == 422


def test_metrics_record_requests_and_errors(client):
    client.get("/tasks")
    client.get("/tasks/999")
    text = client.get("/metrics").text
    assert 'http_requests_total{method="GET",path="/tasks",status="200"}' in text
    assert 'http_errors_total{method="GET",path="/tasks/{task_id}",status="404"}' in text
    assert "http_request_duration_seconds_count" in text
