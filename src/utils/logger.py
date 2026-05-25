"""Logging utility for the audio analysis application."""

import logging
import sys
from pathlib import Path
from typing import Optional

from src.config import (
    LOG_SEVIYE,
    LOG_FORMAT,
    LOG_DOSYA,
    DOSYAYA_LOG,
    KONSOLA_LOG,
)


def setup_logger(
    name: str,
    level: str = LOG_SEVIYE,
    log_file: Optional[Path] = LOG_DOSYA,
) -> logging.Logger:
    """Set up a logger with both file and console handlers.

    Args:
        name: Logger name (usually __name__)
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (None to disable file logging)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers if logger already configured
    if logger.handlers:
        return logger

    formatter = logging.Formatter(LOG_FORMAT)

    # Console handler
    if KONSOLA_LOG:
        try:
            # Python 3.7+ StreamHandler supports encoding param
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(level)
            console_handler.setFormatter(formatter)
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            # Eğer yukarıdaki yöntem başarısız olursa, varsayılanı kullan
            console_handler = logging.StreamHandler()
            console_handler.setLevel(level)
            console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # File handler
    if DOSYAYA_LOG and log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


# Module-level logger
logger = setup_logger(__name__)
