# OpenAI-compatible provider adapter

`OpenAICompatibleAdapter` implements the provider-neutral `ModelAdapter`
protocol using the Chat Completions-compatible HTTP shape. It uses only the
Python standard library and can target compatible hosted or local endpoints.

- HTTPS is required for remote hosts; plain HTTP is permitted only for localhost.
- Credentials are read from the constructor or `OPTIC_MODEL_API_KEY`.
- Request timeout and response bytes are bounded.
- Provider error bodies and secrets are not copied into application logs.
- Context is marked as untrusted reference material.
- The adapter does not implement streaming, retries, tool calling, provider
  capability discovery, or token-aware budgeting.

Configure an explicit endpoint and model in application code. Never commit API
keys. Provider compatibility is not guaranteed merely because an endpoint
accepts a similar URL; test against the exact provider and model.
