import asyncio
import json

import httpx
import pytest
from PIL import Image

from app import hosted, moderation


def mock_provider(monkeypatch, handler):
    monkeypatch.setenv("GROQ_API_KEY", "test-fixture")
    original = httpx.AsyncClient
    monkeypatch.setattr(hosted.httpx, "AsyncClient",
                        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))


def completion(decision="safe", categories=None, extracted_text=""):
    assessment = {"decision": decision, "categories": categories or [],
                  "explanation": "Fixture assessment.", "extracted_text": extracted_text}
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(assessment)}}]}


@pytest.mark.parametrize("decision,categories,expected", [
    ("safe", [], "safe"),
    ("review", ["harassment"], "review"),
    ("block", ["threats"], "unsafe"),
])
def test_text_decisions(monkeypatch, decision, categories, expected):
    mock_provider(monkeypatch, lambda request: httpx.Response(200, json=completion(decision, categories)))
    result = asyncio.run(moderation.analyze_async("text", "Fixture text"))
    assert result["decision"] == expected
    assert all(c["confidence"] is None for c in result["categories"])


@pytest.mark.parametrize("failure", ["malformed", "quota", "timeout"])
def test_provider_failure_holds_for_review(monkeypatch, failure):
    def handler(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("Fixture timeout", request=request)
        if failure == "quota":
            return httpx.Response(429)
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]})
    mock_provider(monkeypatch, handler)
    result = asyncio.run(moderation.analyze_async("text", "Fixture text"))
    assert result["decision"] == "review"
    assert result["status"] == "unavailable"


def test_image_and_embedded_text(monkeypatch):
    requests = []
    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        if len(requests) == 1:
            return httpx.Response(200, json=completion(extracted_text="Fixture caption"))
        return httpx.Response(200, json=completion("block", ["harassment"]))
    mock_provider(monkeypatch, handler)
    with Image.new("RGB", (64, 64)) as image:
        result = asyncio.run(moderation.analyze_async("image", image))
    assert result["decision"] == "unsafe"
    assert requests[0]["messages"][1]["content"][1]["type"] == "image_url"
    assert requests[1]["messages"][1]["content"] == "Fixture caption"
