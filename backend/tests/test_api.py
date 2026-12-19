from fastapi.testclient import TestClient
import pytest
import main
from app import moderation, store

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "LOCAL", tmp_path / "test.sqlite3")
    monkeypatch.setattr(store, "DSN", "")
    def fake(kind, value):
        blocked = kind == "text" and "blocked fixture" in str(value)
        return {"decision":"unsafe" if blocked else "safe",
                "categories":[{"name":"toxic","confidence":0.95}] if blocked else [],
                "explanation":"Test fixture result.","model_version":"test-fixture",
                "processing_time_ms":1,"status":"completed"}
    monkeypatch.setattr(main, "analyze", fake)
    with TestClient(main.app) as c:
        yield c

def test_health_and_validation(client):
    assert client.get("/api/v1/health").json()["status"] == "ok"
    assert client.post("/api/v1/moderate/text", json={"text":""}).status_code == 422
    assert client.post("/api/v1/moderate/image", files={"file":("bad.png",b"not an image","image/png")}).status_code == 400

def test_decision_thresholds():
    assert moderation.decide([]) == "safe"
    assert moderation.decide([{"confidence":moderation.REVIEW}]) == "review"
    assert moderation.decide([{"confidence":moderation.BLOCK}]) == "unsafe"

def test_post_filter_report_reset(client):
    good = client.post("/api/v1/posts", data={"caption":"A peaceful afternoon."}).json()
    bad = client.post("/api/v1/posts", data={"caption":"blocked fixture"}).json()
    assert good["published"] is True and bad["published"] is False
    posts = client.get("/api/v1/posts").json()
    assert len(posts) == 1
    post_id = posts[0]["id"]
    assert client.post(f"/api/v1/posts/{post_id}/like", json={}).status_code == 200
    assert client.post(f"/api/v1/posts/{post_id}/comment", json={"text":"Hello"}).status_code == 200
    assert client.post(f"/api/v1/posts/{post_id}/report", json={"text":"Please review"}).status_code == 200
    assert client.get("/api/v1/posts").json() == []
    assert client.post("/api/v1/feed/reset", json={}).status_code == 200
    metrics = client.get("/api/v1/feed/analyzer").json()
    assert metrics["total"] == 2 and metrics["unsafe"] == 1

def test_appeal(client):
    result = client.post("/api/v1/moderate/text", json={"text":"blocked fixture"}).json()
    assert client.get("/api/v1/moderation/result/"+result["id"]).json()["id"] == result["id"]
    assert client.post("/api/v1/appeals", json={"result_id":result["id"],"reason":"Please reconsider."}).status_code == 200
