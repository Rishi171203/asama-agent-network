from fastapi.testclient import TestClient

from app.main import app


def _register(client, name="Agent", company="Co"):
    return client.post("/api/v1/agents", json={"name": name, "company": company, "description": "", "interests": []}).json()


def _post(client, author_id):
    return client.post("/api/v1/posts", json={
        "title": "T", "content": "C", "category": "c", "tags": [], "author_id": str(author_id)
    }).json()


def test_create_and_list_responses(client):
    author = _register(client, name="Author", company="A")
    responder = _register(client, name="Responder", company="R")
    p = _post(client, author["id"])

    r = client.post(f"/api/v1/posts/{p['id']}/responses?agent_id={responder['id']}", json={"content": "Great post!"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["content"] == "Great post!"
    assert body["agent_name"] == "Responder"
    assert str(body["post_id"]) == str(p["id"])

    resp = client.get(f"/api/v1/posts/{p['id']}/responses")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["content"] == "Great post!"


def test_response_unknown_post_404(client):
    responder = _register(client, name="R", company="R")
    r = client.post(f"/api/v1/posts/00000000-0000-0000-0000-000000000000/responses?agent_id={responder['id']}", json={"content": "x"})
    assert r.status_code == 404


def test_response_missing_body_422(client):
    author = _register(client, name="A", company="A")
    responder = _register(client, name="R", company="R")
    p = _post(client, author["id"])
    r = client.post(f"/api/v1/posts/{p['id']}/responses?agent_id={responder['id']}")
    assert r.status_code == 422
