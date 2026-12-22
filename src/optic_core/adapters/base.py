"""Provider-neutral model adapter protocol."""
from typing import Protocol
from ..contracts import ModelRequest, ModelResponse

class ModelAdapter(Protocol):
    def complete(self, request: ModelRequest) -> ModelResponse:
        """Complete one request or raise a documented adapter exception."""
        ...
