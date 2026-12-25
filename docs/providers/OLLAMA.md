# Ollama Provider Adapter

OPTIC 0.6.5 includes the `OllamaAdapter` (introduced in 0.5.0) in `optic_core.adapters.ollama`. It uses Ollama's native non-streaming `POST /api/chat` endpoint rather than treating Ollama as an arbitrary OpenAI-compatible clone.

## Configuration

```text
OPTIC_MODEL_PROVIDER=ollama
OPTIC_MODEL_NAME=<installed-model-name>
OPTIC_MODEL_BASE_URL=http://127.0.0.1:11434
OPTIC_MODEL_TIMEOUT_SECONDS=120
OPTIC_OLLAMA_API_KEY=
```

The local default is `http://127.0.0.1:11434`. Remote endpoints must use HTTPS. The optional key is accepted only for `ollama.com`; it is never attached to an arbitrary host. Credentials and endpoint configuration remain outside the core provider-neutral contract.

For the OpenAI-compatible adapter use `OPTIC_MODEL_PROVIDER=openai-compatible`, `OPTIC_MODEL_NAME`, `OPTIC_MODEL_BASE_URL`, `OPTIC_MODEL_TIMEOUT_SECONDS`, and `OPTIC_MODEL_API_KEY` as appropriate.

## Request and response behavior

- Sends a `model`, normalized `messages`, and `stream: false` to `/api/chat`.
- Maps OPTIC system/context/prompt content into messages; retrieved context is clearly marked as untrusted data.
- Validates the JSON response and requires a bounded non-empty `message.content` field.
- Normalizes `done_reason`, prompt/evaluation token counts and timing fields when present.
- Provides `list_models()` via `/api/tags` and a bounded `health_check()`.
- Applies a configured timeout, a 2 MB serialized request ceiling, a response-byte ceiling, and normalized HTTP/network errors.
- Does not automatically retry model generation requests.

## Smoke test

```python
from optic_core.adapters.ollama import OllamaAdapter

adapter = OllamaAdapter(model="qwen2.5:7b")
print(adapter.health_check())
print(adapter.list_models())
```

A live integration test requires an Ollama daemon and the selected model already installed. The 0.6.0 validation environment did not contain a running daemon; unit protocol and failure tests ran with a controlled HTTP test server. Do not treat those tests as proof that a particular local model is installed or operational.
