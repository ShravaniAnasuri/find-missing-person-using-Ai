"""Filesystem locations that work locally and on Railway.

Railway mounts persistent storage at ``/app/data``.  Locally, no environment
variable is needed: the project directory continues to hold the database and
the ``resources`` folder exactly as before.
"""

import os
from pathlib import Path


DATA_DIR = Path(os.environ.get("APP_DATA_DIR", Path.cwd())).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "sqlite_database.db"
RESOURCES_DIR = DATA_DIR / "resources"
RESOURCES_DIR.mkdir(parents=True, exist_ok=True)


def image_path(case_id: str) -> Path:
    """Return the persistent path for a case image."""
    return RESOURCES_DIR / f"{case_id}.jpg"
