import pytest
from fastapi.testclient import TestClient
from main import app, EvolveRequest

client = TestClient(app)

def test_read_index():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

def test_get_styles():
    response = client.get("/styles.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]

def test_get_script():
    response = client.get("/script.js")
    assert response.status_code == 200
    assert "application/javascript" in response.headers["content-type"] or "text/javascript" in response.headers["content-type"]

def test_evolve_invalid_request():
    response = client.post("/api/evolve", json={"seed": "a"}) # Too short
    assert response.status_code == 422 # Unprocessable Entity

def test_security_headers():
    response = client.get("/")
    assert "x-content-type-options" in response.headers
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "x-frame-options" in response.headers
    assert response.headers["x-frame-options"] == "DENY"
    assert "content-security-policy" in response.headers

def test_evolve_valid_request():
    # We test if the endpoint accepts a valid request.
    # We won't test the actual streaming output extensively here to avoid real API calls,
    # but we can verify the stream starts.
    response = client.post("/api/evolve", json={"seed": "This is a valid prompt test."})
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
