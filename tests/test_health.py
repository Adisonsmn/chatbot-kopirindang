from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_webhook_ignores_non_text_update():
    r = client.post("/telegram/webhook", json={"update_id": 1})
    assert r.status_code == 200
