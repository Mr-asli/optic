"""Deterministic adapter for tests and local architecture work."""
from collections.abc import Callable
from ..contracts import ModelRequest, ModelResponse

class MockModelAdapter:
    def __init__(self, responder: Callable[[ModelRequest], str] | None = None) -> None:
        self._responder = responder or (lambda request: f"Mock response: {request.prompt}")

    def complete(self, request: ModelRequest) -> ModelResponse:
        content = self._responder(request)
        if not isinstance(content, str):
            raise TypeError("mock responder must return a string")
        return ModelResponse(content=content, provider="mock", model="deterministic-mock")
