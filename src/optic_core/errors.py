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
    """Raised when durable state cannot be safely read or written."""
