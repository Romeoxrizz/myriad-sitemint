"""Shared pytest fixtures. Environment is set before app modules are imported."""
from __future__ import annotations

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="sitemint-test-")
os.environ["SITEMINT_DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["SITEMINT_RATE_LIMIT_PER_MINUTE"] = "0"
os.environ["SITEMINT_SCAN_RATE_LIMIT_PER_MINUTE"] = "0"
os.environ["SITEMINT_AI_API_KEY"] = ""
os.environ["SITEMINT_PAGESPEED_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
