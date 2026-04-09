"""
Application Configuration
=========================

Centralized configuration for the entire application. All configurable values
live here so they can be changed in one place. Values are loaded from environment
variables (via a .env file) with sensible defaults for local development.

This module uses pydantic-settings to validate and type-check configuration at
startup. Other modules import the singleton `settings` instance rather than
reading os.environ directly, which keeps configuration access consistent and
testable.
"""

from pathlib import Path
from pydantic_settings import BaseSettings

# Base directory is the project root (parent of the `app/` package).
BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Typed application settings loaded from environment / .env file."""

    # -- Database --
    database_url: str = f"sqlite:///{BASE_DIR / 'data.db'}"

    # -- Processing defaults --
    default_input_dir: str = str(BASE_DIR / "input_files")
    default_batch_size: int = 5

    # -- Summary tuning --
    # How many "top-scoring" middle sentences to include in the summary.
    summary_middle_sentences: int = 3
    # How many top frequent words to report.
    top_words_limit: int = 10

    # -- Logging --
    log_dir: str = str(BASE_DIR / "logs")
    log_level: str = "INFO"

    model_config = {
        "env_file": str(BASE_DIR / ".env"),
        "env_file_encoding": "utf-8",
    }


# Singleton instance used throughout the app.
settings = Settings()
