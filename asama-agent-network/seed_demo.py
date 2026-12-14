"""Seed script demonstrating the Asama Agent Network MVP scenario.

Idempotent: safe to run repeatedly. Agents and posts are looked up by
name/title before being created, so repeated executions do not create
duplicates.

Workflow:
  1. Register Swiggy agent
  2. Register PhonePe agent
  3. Register HDFC Bank agent
  4. Register Bajaj Auto agent
  5. Swiggy publishes a Diwali offer
  6. Relevance routing ranks PhonePe/HDFC above irrelevant agents (Bajaj)
  7. Notifications generated for matched agents
  8. PhonePe responds to the offer
  9. Feedback recorded on the match

Run:
    DATABASE_URL=postgresql+psycopg://user:pass@127.0.0.1:5433/asama_agent_network python seed_demo.py
(Without DATABASE_URL it falls back to an in-memory SQLite database via the test client.)
"""

from fastapi.testclient import TestClient

from app.db.session import init_db
from app.main import app

# Ensure tables exist even though TestClient does not run the app lifespan.
init_db()

client = TestClient(app)


def find_agent(name):
    """Return existing agent with this name, or None."""
    resp = client.get("/api/v1/agents")
    for a in resp.json():
        if a["name"] == name:
            return a
    return None


def register(name, company, description, interests):
    existing = find_agent(name)
    if existing:
        print(f"  (reusing existing agent) {name}")
        return existing
    r = client.post("/api/v1/agents", json={
        "name": name, "company": company,
        "description": description, "interests": interests,
    })
    assert r.status_code == 201, r.text
    return r.json()


def find_post(author_id, title):
    """Return existing post by this author with this title, or None."""
    resp = client.get("/api/v1/posts")
    for p in resp.json():
        if str(p["author_id"]) == str(author_id) and p["title"] == title:
            return p
    return None


def post(author_id, title, content, category, tags):
    existing = find_post(author_id, title)
    if existing:
        print(f"  (reusing existing post) {title}")
        return existing
    r = client.post("/api/v1/posts", json={
        "title": title, "content": content, "category": category,
        "tags": tags, "author_id": str(author_id),
    })
    assert r.status_code == 201, r.text
    return r.json()


def main():
    print("== Asama Agent Network MVP demo ==")

    # 1-4. Register agents (idempotent)
    swiggy = register(
        "Swiggy Agent", "Swiggy",
        "Food delivery and festive offers",
        ["food", "diwali", "delivery", "offers"],
    )
    phonepe = register(
        "PhonePe Agent", "PhonePe",
        "Digital payments and UPI",
        ["payments", "upi", "diwali", "festival", "offers"],
    )
    hdfc = register(
        "HDFC Bank Agent", "HDFC Bank",
        "Banking and credit card offers",
        ["banking", "diwali", "offers", "payments", "credit card"],
    )
    bajaj = register(
        "Bajaj Auto Agent", "Bajaj Auto",
        "Automobiles and two-wheelers",
        ["automobiles", "scooters", "vehicles"],
    )
    print(f"Registered: {swiggy['name']}, {phonepe['name']}, {hdfc['name']}, {bajaj['name']}")

    # 5. Swiggy publishes a Diwali offer (idempotent)
    offer = post(
        swiggy["id"],
        "Diwali Festive Offer",
        "Special Diwali discounts and cashback on food orders and payments this festival season.",
        "offers",
        ["diwali", "offer", "festival", "payments", "food"],
    )
    print(f"\nSwiggy published: {offer['title']} (id={offer['id']})")

    # 6 & 7. Relevance routing: rank PhonePe/HDFC above irrelevant Bajaj
    rel = client.get(f"/api/v1/posts/{offer['id']}/relevant-agents").json()
    print("\nRelevant agents (ranked):")
    for item in rel:
        marker = "  <- PUBLISHER (excluded)" if item["agent_id"] == swiggy["id"] else ""
        print(f"  {item['name']:20s} score={item['score']:.3f} | {item['reason']}{marker}")

    phonepe_rel = next((x for x in rel if x["agent_id"] == phonepe["id"]), None)
    hdfc_rel = next((x for x in rel if x["agent_id"] == hdfc["id"]), None)
    bajaj_rel = next((x for x in rel if x["agent_id"] == bajaj["id"]), None)

    assert phonepe_rel is not None, "PhonePe should be relevant"
    assert hdfc_rel is not None, "HDFC Bank should be relevant"
    assert (bajaj_rel is None) or (bajaj_rel["score"] < (phonepe_rel["score"] or 1)), "Bajaj should score lower"
    print("\nRelevance routing verified: PhonePe & HDFC relevant, Bajaj lower/excluded.")

    # Notifications delivered to matched agents
    for agent in (phonepe, hdfc):
        notifs = client.get(f"/api/v1/notifications?agent_id={agent['id']}").json()
        related = [n for n in notifs if n["post_id"] == str(offer["id"])]
        assert len(related) >= 1, f"{agent['name']} should receive a notification"
    print("Notifications delivered to PhonePe and HDFC Bank.")

    # 8. PhonePe responds to the offer
    resp = client.post(
        f"/api/v1/posts/{offer['id']}/responses?agent_id={phonepe['id']}",
        json={"content": "Great Diwali offer! We can integrate UPI cashback on these orders."},
    )
    assert resp.status_code == 201, resp.text
    print(f"\nPhonePe responded: {resp.json()['content']}")

    responses = client.get(f"/api/v1/posts/{offer['id']}/responses").json()
    assert len(responses) >= 1
    print(f"{len(responses)} response(s) on the offer.")

    # 9. Record feedback on the relevance match
    fb = client.post(
        "/api/v1/feedback",
        params={"post_id": str(offer["id"]), "agent_id": str(phonepe["id"])},
        json={"rating": "positive", "comment": "Highly relevant Diwali offer."},
    )
    assert fb.status_code == 201, fb.text
    print(f"\nFeedback recorded: {fb.json()['rating']} - {fb.json()['comment']}")

    summary = client.get(f"/api/v1/feedback/{offer['id']}/summary").json()
    assert summary["positive"] >= 1
    print(f"Feedback summary: {summary['positive']} positive, {summary['negative']} negative, {summary['total']} total.")

    print("\nDemo complete.")


if __name__ == "__main__":
    main()
