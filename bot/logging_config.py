"""
logging_config.py

Centralized logging setup for the trading bot.

- Logs INFO and above to console (human friendly).
- Logs DEBUG and above to a rotating file (logs/trading_bot.log),
  capturing every outbound API request, inbound response, and any
  errors/exceptions with full context.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")


def setup_logging(log_level: str = "DEBUG") -> logging.Logger:
    """
    Configure and return the root application logger.

    Console handler -> INFO+ (concise, human-readable progress)
    File handler    -> DEBUG+ (full detail: requests, responses, errors)
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(getattr(logging, log_level.upper(), logging.DEBUG))

    # Avoid duplicate handlers if setup_logging() is called more than once
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler: 2MB per file, keep 5 backups
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger() -> logging.Logger:
    """Fetch the already-configured 'trading_bot' logger (or configure it)."""
    logger = logging.getLogger("trading_bot")
    if not logger.handlers:
        return setup_logging()
    return logger
