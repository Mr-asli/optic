"""Opt-in end-to-end Ollama test; requires an already running local or HTTPS daemon."""
from __future__ import annotations

import os
import pytest

from optic_core.adapters.ollama import OllamaAdapter
from optic_core.contracts import ModelRequest


@pytest.mark.skipif(not os.environ.get("OPTIC_TEST_OLLAMA_URL"), reason="set OPTIC_TEST_OLLAMA_URL to run live Ollama integration")
def test_live_ollama_chat_round_trip():
    url = os.environ["OPTIC_TEST_OLLAMA_URL"]
    model = os.environ.get("OPTIC_TEST_OLLAMA_MODEL", "qwen2.5:7b")
    adapter = OllamaAdapter(model=model, base_url=url,
                            api_key=os.environ.get("OPTIC_TEST_OLLAMA_API_KEY"), timeout=30)
    models = adapter.list_models()
    if model not in models:
        pytest.skip(f"Ollama model {model!r} is not installed on the configured server")
    response = adapter.complete(ModelRequest(prompt="Return exactly the word OPTIC."))
    assert isinstance(response.content, str) and response.content.strip()
    assert response.model == model
