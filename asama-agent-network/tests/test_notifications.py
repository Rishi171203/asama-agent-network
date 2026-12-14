from fastapi.testclient import TestClient

from app.main import app


def _register(client, name="Agent", company="Co", description="", interests=None):
    return client.post("/api/v1/agents", json={
        "name": name, "company": company, "description": description, "interests": interests or []
    }).json()


def _post(client, author_id, title="T", content="C", tags=None):
    return client.post("/api/v1/posts", json={
        "title": title, "content": content, "category": "c", "tags": tags or [], "author_id": str(author_id)
    }).json()


def test_notification_created_on_relevant_post(client):
    publisher = _register(client, name="Pub", company="PubCo", description="food", interests=["food", "diwali"])
    recipient = _register(client, name="Rec", company="RecCo", description="food finance", interests=["food", "offers"])
    p = _post(client, publisher["id"], title="Diwali food", content="food discounts", tags=["food", "diwali", "offers"])

    notifs = client.get(f"/api/v1/notifications?agent_id={recipient['id']}")
    assert notifs.status_code == 200
    related = [n for n in notifs.json() if n["post_id"] == str(p["id"])]
    assert len(related) >= 1

    n = related[0]
    upd = client.patch(f"/api/v1/notifications/{n['id']}/read", json={"is_read": True})
    assert upd.status_code == 200
    assert upd.json()["is_read"] is True


def test_notification_404_when_missing(client):
    upd = client.patch("/api/v1/notifications/00000000-0000-0000-0000-000000000000/read", json={"is_read": True})
    assert upd.status_code == 404
