from fastapi.testclient import TestClient

from app.main import app


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_topics_are_available():
    with TestClient(app) as client:
        response = client.get("/api/topics")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    assert "Operating Systems" in names
    assert "DBMS" in names


def test_progress_starts_with_valid_shape():
    with TestClient(app) as client:
        response = client.get("/api/progress")
    assert response.status_code == 200
    data = response.json()
    assert "total_attempts" in data
    assert "average_score" in data
    assert isinstance(data["topics"], list)
