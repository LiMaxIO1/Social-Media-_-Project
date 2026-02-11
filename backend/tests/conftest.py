import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# IMPORTANT:
# Tests must not touch docker volume (/data). We override env BEFORE importing app.
TEST_DB_PATH = Path("/tmp/social_media_test.db")
TEST_MEDIA_DIR = Path("/tmp/social_media_test_media")

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:////tmp/social_media_test.db"
os.environ["MEDIA_DIR"] = str(TEST_MEDIA_DIR)
os.environ.setdefault("SECRET", "TEST_SECRET")
os.environ.setdefault("ADMIN_EMAIL", "admin@example.com")
os.environ.setdefault("ADMIN_PASSWORD", "Admin12345!")

# Clean previous leftovers
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()
TEST_MEDIA_DIR.mkdir(parents=True, exist_ok=True)

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
