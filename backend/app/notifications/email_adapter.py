import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class EmailProviderAdapter(ABC):
    @abstractmethod
    def send(self, to_email: str, subject: str, body: str) -> bool:
        """Send an email and return True only when confirmed by the provider."""


class NoOpEmailAdapter(EmailProviderAdapter):
    """Default adapter when no external HTTP email provider is configured."""

    def send(self, to_email: str, subject: str, body: str) -> bool:
        logger.info("Email delivery skipped (no provider configured): subject=%s", subject)
        return False


def get_email_adapter() -> EmailProviderAdapter:
    return NoOpEmailAdapter()