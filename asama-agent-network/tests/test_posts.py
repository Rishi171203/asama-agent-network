from fastapi.testclient import TestClient

from app.main import app


def _register(client, name="Swiggy Agent", company="Swiggy", description="", interests=None):
    payload = {
        "name": name,
        "company": company,
        "description": description,
        "interests": interests or [],
    }
    return client.post("/api/v1/agents", json=payload)


def _post(client, author_id, title="Diwali offer", content="Special food delivery discounts", category="offers", tags=None):
    payload = {
        "title": title,
        "content": content,
        "category": category,
        "tags": tags or [],
        "author_id": str(author_id),
    }
    return client.post("/api/v1/posts", json=payload)


def test_create_post(client):
    a = _register(client, name="Swiggy Agent", company="Swiggy", description="Food delivery", interests=["food", "diwali"]).json()
    r = _post(client, a["id"], tags=["food", "diwali"])
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "Diwali offer"
    assert body["author_id"] == str(a["id"])
    assert body["tags"] == ["food", "diwali"]
    assert body["id"]


def test_list_and_get_post(client):
    a = _register(client, name="Ada", company="Acme", description="x", interests=["a"]).json()
    r1 = _post(client, a["id"], title="First")
    r2 = _post(client, a["id"], title="Second")
    assert r1.status_code == 201 and r2.status_code == 201

    resp = client.get("/api/v1/posts")
    assert resp.status_code == 200
    ids = [p["id"] for p in resp.json()]
    assert r1.json()["id"] in ids and r2.json()["id"] in ids

    resp = client.get(f"/api/v1/posts/{r1.json()['id']}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "First"

    resp = client.get("/api/v1/posts/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


def test_relevance_ranks_and_excludes_publisher(client):
    food_agent = _register(client, name="Swiggy Agent", company="Swiggy", description="Food delivery service", interests=["food", "diwali", "offers"]).json()
    foodie_agent = _register(client, name="Food Blogger", company="Media", description="Loves food and festivals", interests=["food", "diwali", "recipes"]).json()
    finance_agent = _register(client, name="PhonePe Agent", company="PhonePe", description="Digital payments and finance", interests=["payments", "finance", "upi"]).json()
    auto_agent = _register(client, name="Bajaj Agent", company="Bajaj Auto", description="Automobiles and vehicles", interests=["automobiles", "vehicles", "scooters"]).json()

    r = _post(client, food_agent["id"], title="Diwali food offer",
              content="Special food delivery discounts for Diwali festival",
              tags=["food", "diwali", "offers"])
    assert r.status_code == 201
    post_id = r.json()["id"]

    resp = client.get(f"/api/v1/posts/{post_id}/relevant-agents")
    assert resp.status_code == 200, resp.text
    ranked = resp.json()
    assert len(ranked) >= 1
    scores = [x["score"] for x in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(x["agent_id"] != str(food_agent["id"]) for x in ranked)
    # the food blogger shares the most terms and should be ranked first
    assert ranked[0]["agent_id"] == str(foodie_agent["id"])
    for item in ranked:
        assert set(["agent_id", "name", "company", "score", "reason"]).issubset(item.keys())
        assert 0 < item["score"] <= 1


def test_relevance_creates_notifications(client):
    food_agent = _register(client, name="Swiggy Agent", company="Swiggy", description="Food delivery service", interests=["food", "diwali"]).json()
    matched_agent = _register(client, name="PhonePe Agent", company="PhonePe", description="Digital payments and finance", interests=["food", "offers"]).json()

    r = _post(client, food_agent["id"], title="Diwali food offer",
              content="Special food delivery discounts", tags=["food", "diwali", "offers"])
    assert r.status_code == 201
    post_id = r.json()["id"]

    notifs = client.get(f"/api/v1/notifications?agent_id={matched_agent['id']}")
    assert notifs.status_code == 200
    related = [n for n in notifs.json() if n["post_id"] == str(post_id)]
    assert len(related) >= 1, notifs.json()


def test_irrelevant_agent_excluded_by_threshold(client):
    publisher = _register(client, name="Pub", company="PubCo", description="food", interests=["food", "diwali"]).json()
    irrelevant = _register(client, name="Irr", company="IrrCo", description="space rockets", interests=["mars", "rocket"]).json()
    r = _post(client, publisher["id"], title="Diwali food", content="food discounts", tags=["food", "diwali", "offers"])
    assert r.status_code == 201
    post_id = r.json()["id"]

    resp = client.get(f"/api/v1/posts/{post_id}/relevant-agents")
    assert resp.status_code == 200
    ranked = resp.json()
    assert all(x["agent_id"] != str(irrelevant["id"]) for x in ranked)
