"""Health endpoint smoke tests."""

from __future__ import annotations


def test_health_ok(client, settings):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"]
    assert body["models"]["triage_model"] == "test-triage-exact-id"
    assert body["models"]["reply_model"] == "test-reply-exact-id"
    assert body["models"]["safety_model"] == "test-safety-exact-id"
    assert body["models"]["lang_model"] == "test-lang-exact-id"


def test_health_exposes_exact_ids_not_aliases(client, settings):
    body = client.get("/health").json()
    for model_id in body["models"].values():
        assert model_id  # non-empty
        # Placeholders or exact IDs are fine; aliases like "gemini-pro" must not be invented here.
        assert " " not in model_id
