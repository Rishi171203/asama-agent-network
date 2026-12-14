from fastapi.testclient import TestClient

from app.main import app


def _register(client, name="Agent", company="Co"):
    return client.post("/api/v1/agents", json={"name": name, "company": company, "description": "", "interests": []}).json()


def _post(client, author_id):
    return client.post("/api/v1/posts", json={
        "title": "T", "content": "C", "category": "c", "tags": [], "author_id": str(author_id)
    }).json()


def test_create_and_summary_feedback(client):
    author = _register(client, name="Author", company="A")
    giver = _register(client, name="Giver", company="G")
    p = _post(client, author["id"])

    r1 = client.post("/api/v1/feedback", params={"post_id": str(p["id"]), "agent_id": str(giver["id"])}, json={"rating": "positive", "comment": "Helpful"})
    assert r1.status_code == 201, r1.text
    r2 = client.post("/api/v1/feedback", params={"post_id": str(p["id"]), "agent_id": str(giver["id"])}, json={"rating": "negative", "comment": "Not relevant"})
    assert r2.status_code == 201

    summary = client.get(f"/api/v1/feedback/{p['id']}/summary")
    assert summary.status_code == 200
    body = summary.json()
    assert body["positive"] == 1
    assert body["negative"] == 1
    assert body["total"] == 2


def test_list_feedback(client):
    author = _register(client, name="A", company="A")
    giver = _register(client, name="G", company="G")
    p = _post(client, author["id"])
    client.post("/api/v1/feedback", params={"post_id": str(p["id"]), "agent_id": str(giver["id"])}, json={"rating": "positive"})

    resp = client.get(f"/api/v1/feedback?post_id={p['id']}")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_feedback_invalid_rating_422(client):
    author = _register(client, name="A", company="A")
    giver = _register(client, name="G", company="G")
    p = _post(client, author["id"])
    r = client.post(
        "/api/v1/feedback",
        params={"post_id": str(p["id"]), "agent_id": str(giver["id"])},
        json={"rating": "neutral"},
    )
    assert r.status_code == 422
