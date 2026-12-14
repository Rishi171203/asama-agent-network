from fastapi.testclient import TestClient

from app.main import app


def _register(client, name="Agent", company="Co"):
    return client.post("/api/v1/agents", json={"name": name, "company": company, "description": "", "interests": []}).json()


def test_subscribe_and_list(client):
    a = _register(client, name="Follower", company="F")
    b = _register(client, name="Followee", company="B")

    r = client.post("/api/v1/subscriptions", json={"follower_id": str(a["id"]), "followee_id": str(b["id"])})
    assert r.status_code == 201, r.text
    sub = r.json()
    assert sub["follower_id"] == str(a["id"])
    assert sub["followee_id"] == str(b["id"])

    r2 = client.post("/api/v1/subscriptions", json={"follower_id": str(a["id"]), "followee_id": str(b["id"])})
    assert r2.status_code == 409

    r3 = client.post("/api/v1/subscriptions", json={"follower_id": str(a["id"]), "followee_id": str(a["id"])})
    assert r3.status_code == 400

    resp = client.get(f"/api/v1/subscriptions?follower_id={a['id']}")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    resp = client.get(f"/api/v1/subscriptions/{b['id']}")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_subscribe_unknown_agent_404(client):
    a = _register(client, name="A", company="A")
    r = client.post("/api/v1/subscriptions", json={"follower_id": str(a["id"]), "followee_id": "00000000-0000-0000-0000-000000000000"})
    assert r.status_code == 404
