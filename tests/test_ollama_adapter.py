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
