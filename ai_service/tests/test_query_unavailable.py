import httpx
from openai import RateLimitError

from app import agent
from app.main import app


def raise_rate_limit(client, model, messages, allow_tools):
    request = httpx.Request("POST", "https://example.invalid/chat/completions")
    raise RateLimitError(
        "rate limited",
        response=httpx.Response(429, request=request),
        body=None,
    )


def test_query_reports_unavailable_when_model_rate_limits(monkeypatch):
    monkeypatch.setattr(agent, "create_model_completion", raise_rate_limit)

    reply = app.test_client().post(
        "/query", json={"question": "Tell me about HB-LAP-1001."}
    )

    assert reply.status_code == 503
    assert reply.get_json()["message"] == agent.SERVICE_BUSY_MESSAGE
