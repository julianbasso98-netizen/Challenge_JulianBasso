"""
Logging Configuration
=====================

Configures Python's standard logging for the application. Two handlers are set
up:

1. **Console handler** – writes to stdout so logs are visible during
   development.
2. **File handler** – writes to `logs/app.log` (rotated at 5 MB, keeping 3
   backups) so logs persist across restarts for post-mortem analysis.

Every module in the project uses `logging.getLogger(__name__)` to obtain a
child logger. This module only needs to be called once at startup (from
`lifespan.py`) to configure the root "app" logger that all children inherit.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from app.core.config import settings


def setup_logging() -> None:
    """Configure the root 'app' logger with console and file handlers."""

    # Ensure the log directory exists.
    os.makedirs(settings.log_dir, exist_ok=True)

    logger = logging.getLogger("app")
    logger.setLevel(settings.log_level)

    # Avoid adding duplicate handlers if this function is called more than once
    # (e.g. during tests).
    if logger.handlers:
        return

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Rotating file handler (5 MB per file, 3 backups)
    log_file = os.path.join(settings.log_dir, "app.log")
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
