def _payload(**overrides):
    data = {
        "name": "Ada",
        "company": "Asama",
        "description": "An agent",
        "interests": ["nlp", "agents"],
        "webhook_url": "https://example.com/hook",
        "is_verified": True,
    }
    data.update(overrides)
    return data


def test_create_agent(client):
    response = client.post("/api/v1/agents", json=_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Ada"
    assert body["company"] == "Asama"
    assert body["description"] == "An agent"
    assert body["interests"] == ["nlp", "agents"]
    assert body["webhook_url"] == "https://example.com/hook"
    assert body["is_verified"] is True
    assert body["id"]
    assert body["created_at"]


def test_create_agent_minimal_defaults(client):
    response = client.post(
        "/api/v1/agents", json={"name": "Bob", "company": "Corp"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["description"] is None
    assert body["interests"] == []
    assert body["webhook_url"] is None
    assert body["is_verified"] is False


def test_create_agent_missing_name(client):
    response = client.post("/api/v1/agents", json={"company": "Corp"})
    assert response.status_code == 422


def test_create_agent_blank_name(client):
    response = client.post(
        "/api/v1/agents", json={"name": "   ", "company": "Corp"}
    )
    assert response.status_code == 422


def test_list_agents(client):
    client.post("/api/v1/agents", json=_payload(name="One"))
    client.post("/api/v1/agents", json=_payload(name="Two"))
    response = client.get("/api/v1/agents")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_agent(client):
    created = client.post("/api/v1/agents", json=_payload()).json()
    response = client.get(f"/api/v1/agents/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_agent_not_found(client):
    response = client.get("/api/v1/agents/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_get_agent_invalid_uuid(client):
    response = client.get("/api/v1/agents/not-a-uuid")
    assert response.status_code == 422


def test_update_agent(client):
    created = client.post("/api/v1/agents", json=_payload()).json()
    response = client.patch(
        f"/api/v1/agents/{created['id']}", json={"company": "NewCo"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["company"] == "NewCo"
    assert body["name"] == "Ada"
    assert set(body.keys()) == set(created.keys())


def test_update_agent_not_found(client):
    response = client.patch(
        "/api/v1/agents/00000000-0000-0000-0000-000000000000",
        json={"company": "X"},
    )
    assert response.status_code == 404


def test_delete_agent(client):
    created = client.post("/api/v1/agents", json=_payload()).json()
    response = client.delete(f"/api/v1/agents/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/api/v1/agents/{created['id']}").status_code == 404


def test_delete_agent_not_found(client):
    response = client.delete(
        "/api/v1/agents/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
