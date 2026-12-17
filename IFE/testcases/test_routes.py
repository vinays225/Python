def csrf(client, path): return client.get(path).text.split('name="csrf" value="')[1].split('"')[0]


def test_health_and_docs_disabled(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").status_code == 200
    assert client.get("/docs").status_code == 404
    assert "ife_http_requests_total" in client.get("/metrics").text


def test_investigation_flow(auth_client):
    token = csrf(auth_client, "/investigations/new/")
    response = auth_client.post("/investigations/new/", data={"title": "Payments timeout", "description": "Production errors", "environment": "production", "csrf": token})
    assert "Payments timeout" in response.text
    assert "PENDING" in response.text


def test_workspace_creation(auth_client):
    token = csrf(auth_client, "/workspaces/")
    response = auth_client.post("/workspaces/new/", data={"name": "Security Operations", "csrf": token})
    assert "Security Operations" in response.text

