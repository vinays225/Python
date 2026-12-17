import logging

logger = logging.getLogger(__name__)


def send_email(to: str, subject: str, body: str) -> None:
    logger.info("Email scaffold: to=%s subject=%s body_length=%d", to, subject, len(body))

