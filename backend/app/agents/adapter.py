"""AI provider boundary used by every Guardian Circle AI feature."""

from typing import Literal

from app.config import Settings

AISource = Literal["mock", "real", "fallback"]


class AIAdapter:
    """Report the active AI mode until feature-specific methods are added."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._last_source: AISource = "mock" if settings.mock_mode else "real"

    @property
    def mode(self) -> Literal["mock", "real"]:
        """Return the configured provider mode."""

        return "mock" if self._settings.mock_mode else "real"

    def record_source(self, source: AISource) -> None:
        """Record honest provenance for health and UI indicators."""

        self._last_source = source

    @property
    def last_source(self) -> AISource:
        """Return the source used by the most recent AI response."""

        return self._last_source
