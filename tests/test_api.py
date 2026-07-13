"""API tests for the RAG Knowledge Assistant."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint(api_client: TestClient):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["indexed_chunks"] > 0


def test_search_endpoint_returns_sources(api_client: TestClient):
    response = api_client.post(
        "/search",
        json={"question": "How do I create a workspace?", "top_k": 2},
    )

    data = response.json()
    assert response.status_code == 200
    assert data["sources"]
    assert data["sources"][0]["source_id"] == "S1"


def test_search_endpoint_rejects_short_question(api_client: TestClient):
    """The /search endpoint should reject questions shorter than min_length=3."""

    response = api_client.post("/search", json={"question": "Hi"})

    assert response.status_code == 422


def test_search_endpoint_rejects_empty_body(api_client: TestClient):
    """The /search endpoint should reject an empty request body."""

    response = api_client.post("/search", json={})

    assert response.status_code == 422


def test_ask_endpoint_returns_answer_and_sources(api_client: TestClient):
    response = api_client.post(
        "/ask",
        json={"question": "What headers are required for workspace creation?"},
    )

    data = response.json()
    assert response.status_code == 200
    assert data["grounded"] is True
    assert data["answer_mode"] == "test"
    assert data["sources"]
    assert "[S1]" in data["answer"]


def test_ask_endpoint_rejects_short_question(api_client: TestClient):
    response = api_client.post("/ask", json={"question": "Hi"})

    assert response.status_code == 422


def test_ask_endpoint_no_sources_returns_ungrounded(api_client: TestClient):
    """When min_score is very high, no sources pass and the response should be ungrounded."""

    response = api_client.post(
        "/ask",
        json={"question": "Something totally unrelated", "min_score": 0.99},
    )

    data = response.json()
    assert response.status_code == 200
    assert data["grounded"] is False
    assert data["answer_mode"] == "none"
    assert data["sources"] == []


def test_search_endpoint_respects_top_k(api_client: TestClient):
    """Requesting top_k=1 should return at most 1 source."""

    response = api_client.post(
        "/search",
        json={"question": "How do I create a workspace?", "top_k": 1},
    )

    data = response.json()
    assert response.status_code == 200
    assert len(data["sources"]) <= 1
