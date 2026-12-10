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


def test_parse_command():
    from app.telegram.commands import parse_command

    assert parse_command("/start") == "start"
    assert parse_command("/reset@RindangOpsBot") == "reset"
    assert parse_command("/Bantuan sekarang") == "bantuan"
    assert parse_command("Berapa omzet Oktober?") is None


def test_webhook_commands_do_not_call_agent(monkeypatch):
    import app.telegram.webhook as wh

    monkeypatch.setattr(wh, "ask", lambda *a: (_ for _ in ()).throw(AssertionError("agent dipanggil")))
    resets = []
    monkeypatch.setattr(wh, "reset_thread", resets.append)
    for text in ("/start", "/bantuan", "/contoh", "/reset", "/tidakada"):
        r = client.post("/telegram/webhook", json={"update_id": 2, "message": {"chat": {"id": 7}, "text": text}})
        assert r.status_code == 200
    assert resets == ["7"]


def test_webhook_agent_error_still_returns_200(monkeypatch):
    import app.telegram.webhook as wh

    monkeypatch.setattr(wh, "ask", lambda *a: 1 / 0)
    r = client.post("/telegram/webhook", json={"update_id": 3, "message": {"chat": {"id": 7}, "text": "halo"}})
    assert r.status_code == 200
