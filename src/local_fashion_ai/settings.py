"""Parse the local application configuration."""

from collections.abc import Mapping
from dataclasses import dataclass
from os import environ

LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
_PORT_ERROR = "LFA_ENGINE_PORT must be an integer between 1 and 65535."


class ConfigurationError(ValueError):
    """A known setting is invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    engine_port: int = 8188
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        if type(self.engine_port) is not int or not 1 <= self.engine_port <= 65535:
            raise ConfigurationError(_PORT_ERROR)
        if not isinstance(self.log_level, str) or self.log_level not in LOG_LEVELS:
            raise ConfigurationError(
                "LFA_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR or CRITICAL."
            )

    @property
    def engine_url(self) -> str:
        return f"http://127.0.0.1:{self.engine_port}"

    @classmethod
    def from_environment(cls, values: Mapping[str, str] | None = None) -> "Settings":
        """Read only the supported keys, leaving the process environment untouched."""
        source = environ if values is None else values
        port = source.get("LFA_ENGINE_PORT", "8188")
        if len(port) > 5 or not port.isascii() or not port.isdecimal():
            raise ConfigurationError(_PORT_ERROR)
        return cls(
            engine_port=int(port),
            log_level=source.get("LFA_LOG_LEVEL", "INFO"),
        )
