"""Shared, stable error types for OPTIC core components."""

class OpticError(Exception):
    """Base class for expected OPTIC failures."""

class ConfigurationError(OpticError, ValueError):
    """Raised when configuration is invalid or internally inconsistent."""

class ContractError(OpticError, ValueError):
    """Raised when a public contract receives invalid data."""

class AdapterError(OpticError):
    """Raised when an external model adapter fails."""

class PersistenceError(OpticError):
    """Raised when durable state cannot be safely read or written.

    ``code`` is a stable machine-readable discriminator for callers that need
    to distinguish memory identity and merge conflicts from I/O failures.
    """

    def __init__(self, message: str, *, code: str | None = None,
                 record_id: str | None = None, field: str | None = None,
                 previous: object = None, incoming: object = None) -> None:
        super().__init__(message)
        self.code = code
        self.record_id = record_id
        self.field = field
        self.previous = previous
        self.incoming = incoming
