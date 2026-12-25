from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from optic_core.adapters.openai_compatible import OpenAICompatibleAdapter
from optic_core.contracts import ModelRequest
from optic_core.errors import AdapterError


class _Response:
    def __init__(self, payload: dict):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self, limit: int):
        return self.payload[:limit]


class _Opener:
    def __init__(self, response: _Response):
        self.response = response
        self.request = None
        self.timeout = None

    def open(self, request, *, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


def test_openai_compatible_adapter_sends_bounded_custom_headers_and_normalizes_response():
    adapter = OpenAICompatibleAdapter(
        base_url="https://api.example.test/v1", model="test-model", timeout=2.5,
        extra_headers={"X-Client-Tag": "optic"},
    )
    opener = _Opener(_Response({"choices": [{"message": {"content": "answer"}, "finish_reason": "stop"}],
                               "usage": {"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5}}))
    with patch("urllib.request.build_opener", return_value=opener):
        result = adapter.complete(ModelRequest("task", "prompt"))
    assert result.content == "answer"
    assert result.usage["total_tokens"] == 5
    assert opener.timeout == 2.5
    assert opener.request.get_header("X-client-tag") == "optic"


def test_openai_compatible_adapter_rejects_unsafe_headers_and_invalid_authority():
    invalid_headers = (
        {"Host": "attacker.invalid"}, {"Authorization": "Bearer attacker"},
        {"Content-Length": "0"}, {"content-type": "text/plain"},
        {"X-Test": "bad\r\nInjected: yes"}, {"x-test": "a", "X-Test": "b"},
        {"X-Test": "x" * 2_049},
    )
    for headers in invalid_headers:
        with pytest.raises(ValueError, match="extra_headers"):
            OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m", extra_headers=headers)
    with pytest.raises(ValueError, match="timeout"):
        OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m", timeout=10**1_000)
    with pytest.raises(ValueError, match="invalid port"):
        OpenAICompatibleAdapter(base_url="https://api.example.test:invalid/v1", model="m")
    with pytest.raises(ValueError, match="clean HTTP"):
        OpenAICompatibleAdapter(base_url="https://:443/v1", model="m")
    with pytest.raises(ValueError, match="api_key"):
        OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m", api_key="x\nInjected")


def test_openai_compatible_adapter_normalizes_provider_failure():
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")
    opener = _Opener(_Response({"choices": []}))
    with patch("urllib.request.build_opener", return_value=opener):
        with pytest.raises(AdapterError, match="invalid response"):
            adapter.complete(ModelRequest("task", "prompt"))


def test_openai_compatible_adapter_normalizes_surrounding_base_url_whitespace():
    adapter = OpenAICompatibleAdapter(
        base_url="  https://api.example.test/v1/  ", model="m",
    )
    assert adapter.base_url == "https://api.example.test/v1"


def test_openai_compatible_adapter_rejects_cookie_override():
    with pytest.raises(ValueError, match="extra_headers"):
        OpenAICompatibleAdapter(
            base_url="https://api.example.test/v1", model="m",
            extra_headers={"Cookie": "session=secret"},
        )


def test_openai_compatible_adapter_normalizes_http_protocol_failure():
    import http.client
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")

    class BrokenResponse(_Response):
        def read(self, limit):
            raise http.client.IncompleteRead(b"partial")

    with patch("urllib.request.build_opener", return_value=_Opener(BrokenResponse({}))):
        with pytest.raises(AdapterError, match="request failed"):
            adapter.complete(ModelRequest("task", "prompt"))


def test_openai_compatible_adapter_rejects_port_zero_and_oversized_url():
    with pytest.raises(ValueError, match="port"):
        OpenAICompatibleAdapter(base_url="https://api.example.test:0/v1", model="m")
    with pytest.raises(ValueError, match="bounded"):
        OpenAICompatibleAdapter(base_url="https://api.example.test/" + "x" * 9_000, model="m")


def test_openai_compatible_adapter_rejects_all_control_characters_in_api_key():
    for key in ("a\x00b", "a\tb", "a\x7fb"):
        with pytest.raises(ValueError, match="api_key"):
            OpenAICompatibleAdapter(
                base_url="https://api.example.test/v1", model="m", api_key=key,
            )


def test_openai_compatible_adapter_constructor_rejects_invalid_values(monkeypatch):
    bad = [
        {"base_url": "", "model": "m"},
        {"base_url": "https://api.example.test", "model": ""},
        {"base_url": "https://api.example.test", "model": "m", "timeout": True},
        {"base_url": "https://api.example.test", "model": "m", "timeout": float("nan")},
        {"base_url": "https://api.example.test", "model": "m", "max_response_bytes": True},
        {"base_url": "http://remote.example.test", "model": "m"},
        {"base_url": "https://user:pass@api.example.test", "model": "m"},
        {"base_url": "https://api.example.test?x=1", "model": "m"},
        {"base_url": "https://api.example.test#frag", "model": "m"},
        {"base_url": "https://api.example.test", "model": "m", "extra_headers": []},
        {"base_url": "https://api.example.test", "model": "m", "extra_headers": {"X" + str(i): "v" for i in range(17)}},
    ]
    for kwargs in bad:
        with pytest.raises(ValueError):
            OpenAICompatibleAdapter(**kwargs)


def test_openai_compatible_adapter_uses_environment_key_and_sends_context(monkeypatch):
    monkeypatch.setenv("OPTIC_MODEL_API_KEY", "env-secret")
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")
    opener = _Opener(_Response({"choices": [{"message": {"content": "ok"}}]}))
    with patch("urllib.request.build_opener", return_value=opener):
        result = adapter.complete(ModelRequest("task", "prompt", context=("context",)))
    assert result.content == "ok"
    assert opener.request.get_header("Authorization") == "Bearer env-secret"
    body = json.loads(opener.request.data)
    assert body["messages"][0]["role"] == "system"


def test_openai_compatible_adapter_normalizes_http_and_json_failures():
    import urllib.error
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")
    class ErrorOpener:
        def open(self, request, *, timeout):
            raise urllib.error.HTTPError(request.full_url, 503, "down", {}, None)
    with patch("urllib.request.build_opener", return_value=ErrorOpener()):
        with pytest.raises(AdapterError, match="request failed"):
            adapter.complete(ModelRequest("task", "prompt"))
    class BadJson(_Response):
        def __init__(self): self.payload = b"not-json"
    with patch("urllib.request.build_opener", return_value=_Opener(BadJson())):
        with pytest.raises(AdapterError, match="invalid response"):
            adapter.complete(ModelRequest("task", "prompt"))
    with patch("urllib.request.build_opener", return_value=_Opener(_Response({"choices": [{"message": {"content": "x"}, "finish_reason": "x" * 129}]}))):
        with pytest.raises(AdapterError, match="invalid response"):
            adapter.complete(ModelRequest("task", "prompt"))


def test_openai_compatible_adapter_enforces_request_and_response_size_limits():
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m", max_response_bytes=1)
    with patch("urllib.request.build_opener", return_value=_Opener(_Response({"x": "y"}))):
        with pytest.raises(AdapterError, match="size limit"):
            adapter.complete(ModelRequest("task", "prompt"))
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")
    with pytest.raises(AdapterError, match="request exceeded"):
        adapter.complete(ModelRequest("task", "x" * 2_100_000))


def test_openai_compatible_adapter_rejects_non_text_content_and_non_dict_usage():
    adapter = OpenAICompatibleAdapter(base_url="https://api.example.test/v1", model="m")
    invalid_content = _Response({"choices": [{"message": {"content": 7}}]})
    with patch("urllib.request.build_opener", return_value=_Opener(invalid_content)):
        with pytest.raises(AdapterError, match="invalid response"):
            adapter.complete(ModelRequest("task", "prompt"))
    non_dict_usage = _Response({"choices": [{"message": {"content": "ok"}}], "usage": [1, 2]})
    with patch("urllib.request.build_opener", return_value=_Opener(non_dict_usage)):
        assert adapter.complete(ModelRequest("task", "prompt")).usage == {}


def test_openai_no_redirect_handler_refuses_redirect():
    from optic_core.adapters.openai_compatible import _NoRedirect
    assert _NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://evil.test") is None
