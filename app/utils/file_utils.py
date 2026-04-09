"""
File Utilities
===============

Helper functions for discovering and reading text files from the filesystem.
Used by the processor service to locate input files and load their content.

These are intentionally simple, pure functions with no side effects beyond
filesystem reads. They raise standard Python exceptions on failure, which the
caller is expected to handle.
"""

import logging
import os
from pathlib import Path

logger = logging.getLogger("app.utils.file_utils")


def list_txt_files(directory: str) -> list[str]:
    """Return sorted list of absolute paths to .txt files in `directory`.

    Only looks at the immediate directory (no recursive descent) to keep
    behavior predictable and easy to reason about.
    """
    dir_path = Path(directory)
    if not dir_path.is_dir():
        raise FileNotFoundError(f"Directory does not exist: {directory}")

    txt_files = sorted(
        str(f) for f in dir_path.iterdir() if f.is_file() and f.suffix == ".txt"
    )
    logger.info("Found %d .txt file(s) in %s", len(txt_files), directory)
    return txt_files


def read_file(filepath: str) -> str:
    """Read and return the full text content of a file.

    Uses UTF-8 with error replacement so a single bad byte doesn't crash
    the entire processing run.
    """
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def directory_exists(path: str) -> bool:
    """Check whether the given path points to an existing directory."""
    return os.path.isdir(path)
