from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from optic_core.adapters.ollama import OllamaAdapter
from optic_core.contracts import ModelRequest
from optic_core.errors import AdapterError


class FakeResponse:
    def __init__(self, value: dict):
        self.data = json.dumps(value).encode("utf-8")
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return None
    def read(self, limit=-1):
        return self.data[:limit]


class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.request = None
        self.timeout = None

    def open(self, request, *, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


def test_ollama_native_chat_normalizes_output_usage_and_metadata():
    payload = {
        "model": "qwen3:latest", "done": True, "done_reason": "stop",
        "message": {"role": "assistant", "content": "answer"},
        "prompt_eval_count": 11, "eval_count": 7, "total_duration": 1234,
    }
    adapter = OllamaAdapter(model="qwen3:latest")
    opener = FakeOpener(FakeResponse(payload))
    with patch("urllib.request.build_opener", return_value=opener):
        result = adapter.complete(ModelRequest("task", "question", context=("untrusted note",)))
    assert result.content == "answer"
    assert result.provider == "ollama"
    assert result.usage["total_tokens"] == 18
    assert result.metadata["total_duration"] == 1234
    body = json.loads(opener.request.data)
    assert body["stream"] is False
    assert body["messages"][0]["role"] == "system"
    assert "untrusted reference data" in body["messages"][0]["content"]


def test_ollama_rejects_remote_http_and_foreign_host_credentials():
    with pytest.raises(ValueError):
        OllamaAdapter(model="m", base_url="http://example.test")
    with pytest.raises(ValueError):
        OllamaAdapter(model="m", base_url="https://example.test", api_key="secret")


def test_ollama_list_models_validates_response_shape():
    adapter = OllamaAdapter(model="m")
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"models": [{"name": "a"}, {"name": "b"}]}))):
        assert adapter.list_models() == ("a", "b")
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"unexpected": []}))):
        with pytest.raises(AdapterError):
            adapter.list_models()


def test_ollama_rejects_invalid_chat_payload():
    adapter = OllamaAdapter(model="m")
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"message": {"content": 7}}))):
        with pytest.raises(AdapterError):
            adapter.complete(ModelRequest("t", "hello"))


def test_ollama_timeout_overflow_is_a_validation_error():
    with pytest.raises(ValueError, match="timeout"):
        OllamaAdapter(model="m", timeout=10**1_000)


def test_ollama_normalizes_http_protocol_failure():
    import http.client
    adapter = OllamaAdapter(model="m")

    class BrokenResponse(FakeResponse):
        def read(self, limit=-1):
            raise http.client.IncompleteRead(b"partial")

    with patch("urllib.request.build_opener", return_value=FakeOpener(BrokenResponse({}))):
        with pytest.raises(AdapterError, match="request failed"):
            adapter.complete(ModelRequest("task", "prompt"))


def test_ollama_rejects_port_zero_and_unsafe_api_keys():
    with pytest.raises(ValueError, match="port"):
        OllamaAdapter(model="m", base_url="http://localhost:0")
    for key in ("x\x00y", "x\ty", "x" * 4_097):
        with pytest.raises(ValueError, match="api_key"):
            OllamaAdapter(model="m", base_url="https://ollama.com", api_key=key)


def test_ollama_rejects_oversized_base_url():
    with pytest.raises(ValueError, match="bounded"):
        OllamaAdapter(model="m", base_url="https://ollama.com/" + "x" * 9_000)


def test_ollama_constructor_rejects_invalid_values():
    invalid = [
        {"model": ""}, {"model": "x" * 257}, {"model": "m", "base_url": ""},
        {"model": "m", "timeout": True}, {"model": "m", "timeout": float("nan")},
        {"model": "m", "max_response_bytes": True}, {"model": "m", "max_response_bytes": 2_000_001},
        {"model": "m", "keep_alive": True}, {"model": "m", "keep_alive": " "},
        {"model": "m", "keep_alive": "x" * 65}, {"model": "m", "base_url": "ftp://localhost"},
        {"model": "m", "base_url": "http://remote.example.test"},
        {"model": "m", "base_url": "https://user:pass@ollama.com"},
        {"model": "m", "base_url": "https://ollama.com?query=x"},
        {"model": "m", "base_url": "https://ollama.com#fragment"},
    ]
    for kwargs in invalid:
        with pytest.raises(ValueError):
            OllamaAdapter(**kwargs)


def test_ollama_request_normalizes_http_statuses_and_invalid_payloads():
    import urllib.error
    adapter = OllamaAdapter(model="m")
    class ErrorOpener:
        def __init__(self, code): self.code = code
        def open(self, request, *, timeout):
            raise urllib.error.HTTPError(request.full_url, self.code, "provider body must not leak", {}, None)
    for code, message in ((404, "not found"), (401, "authentication"), (429, "rate limit"),
                          (500, "server error"), (418, "HTTP 418")):
        with patch("urllib.request.build_opener", return_value=ErrorOpener(code)):
            with pytest.raises(AdapterError, match=message):
                adapter._request("/api/tags")
    class BadJson(FakeResponse):
        def __init__(self): self.data = b"not-json"
    with patch("urllib.request.build_opener", return_value=FakeOpener(BadJson())):
        with pytest.raises(AdapterError, match="invalid JSON"):
            adapter._request("/api/tags")
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"error": "failed"}))):
        with pytest.raises(AdapterError, match="provider error"):
            adapter._request("/api/tags")


def test_ollama_request_rejects_oversized_body_and_response():
    adapter = OllamaAdapter(model="m")
    with pytest.raises(AdapterError, match="request exceeded"):
        adapter._request("/api/chat", payload={"x": "y" * 2_000_001})
    adapter = OllamaAdapter(model="m", max_response_bytes=1)
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"models": []}))):
        with pytest.raises(AdapterError, match="byte limit"):
            adapter._request("/api/tags")


def test_ollama_complete_validates_request_and_response_usage_fields():
    adapter = OllamaAdapter(model="m", keep_alive="5m")
    with pytest.raises(TypeError):
        adapter.complete("not a request")
    payload = {"message": {"content": "ok"}, "prompt_eval_count": True,
               "eval_count": -1, "total_duration": True, "done": False,
               "model": "m"}
    opener = FakeOpener(FakeResponse(payload))
    with patch("urllib.request.build_opener", return_value=opener):
        result = adapter.complete(ModelRequest("task", "prompt"))
    assert result.content == "ok" and result.usage == {}
    assert result.finish_reason == "unknown" and result.metadata == {}
    body = json.loads(opener.request.data)
    assert body["keep_alive"] == "5m"


def test_ollama_remote_model_listing_is_rejected_and_health_check_works():
    remote = OllamaAdapter(model="m", base_url="https://ollama.com")
    with pytest.raises(AdapterError, match="only for a local"):
        remote.list_models()
    local = OllamaAdapter(model="m")
    opener = FakeOpener(FakeResponse({"models": [{"name": "b"}, {"name": "a"}, {"name": "a"}, None, {"name": " "}]}))
    with patch("urllib.request.build_opener", return_value=opener):
        assert local.list_models() == ("a", "b")
    with patch.object(local, "list_models", return_value=()):
        assert local.health_check() is True


def test_ollama_remaining_contract_branches():
    from optic_core.adapters.ollama import _NoRedirect
    assert _NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://evil.test") is None
    assert OllamaAdapter(model="m").capabilities["model_listing"] is True
    assert OllamaAdapter(model="m", base_url="https://ollama.com").capabilities["model_listing"] is False
    with pytest.raises(ValueError, match="invalid port"):
        OllamaAdapter(model="m", base_url="http://localhost:bad")
    with pytest.raises(AdapterError, match="did not contain text"):
        with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse({"message": {"content": 5}}))):
            OllamaAdapter(model="m").complete(ModelRequest("task", "prompt"))
    with pytest.raises(AdapterError, match="text response exceeds"):
        with patch("optic_core.adapters.ollama._DEFAULT_MAX_RESPONSE_BYTES", 2_000_100):
            adapter = OllamaAdapter(model="m", max_response_bytes=2_000_000)
            with patch.object(adapter, "_request", return_value={"message": {"content": "x" * 2_000_001}}):
                adapter.complete(ModelRequest("task", "prompt"))


def test_ollama_api_key_header_and_non_object_response_shape():
    adapter = OllamaAdapter(model="m", base_url="https://ollama.com", api_key="secret")
    opener = FakeOpener(FakeResponse({"ok": True}))
    with patch("urllib.request.build_opener", return_value=opener):
        assert adapter._request("/api/tags") == {"ok": True}
    assert opener.request.get_header("Authorization") == "Bearer secret"
    with patch("urllib.request.build_opener", return_value=FakeOpener(FakeResponse([1, 2]))):
        with pytest.raises(AdapterError, match="unexpected response shape"):
            adapter._request("/api/tags")
