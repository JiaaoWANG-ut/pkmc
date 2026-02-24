"""PKMC - Parallel Kinetic Monte Carlo framework."""

__version__ = "0.1.0"


class PKMCError(Exception):
    """Base exception for PKMC."""


class ConfigError(PKMCError):
    """Configuration error."""


class CalculatorError(PKMCError):
    """Calculator setup error."""


class ValidationError(PKMCError):
    """TS validation error."""
