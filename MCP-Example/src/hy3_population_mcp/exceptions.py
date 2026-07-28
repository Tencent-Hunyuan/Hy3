"""Domain exceptions for population data loading and validation."""


class PopulationDataError(Exception):
    """Base exception for population data failures."""


class DataDirectoryError(PopulationDataError):
    """Raised when the configured data directory is invalid."""


class DataSchemaError(PopulationDataError):
    """Raised when a source CSV does not match its required schema."""


class DataValidationError(PopulationDataError):
    """Raised when normalized population data fails integrity checks."""


class ToolInputError(ValueError):
    """Raised when an MCP tool receives an invalid population query."""


class Hy3ConfigurationError(PopulationDataError):
    """Raised when Hy3 API configuration is missing or invalid."""


class Hy3RequestError(PopulationDataError):
    """Raised when a Hy3 API request fails or returns an unusable response."""
