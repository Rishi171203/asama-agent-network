import os
import tempfile
from pathlib import Path

os.environ["DATABASE_URL"] = (
    f"sqlite:///{Path(tempfile.mkdtemp()).as_posix()}/test.db"
)

import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import get_engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=get_engine())
    Base.metadata.create_all(bind=get_engine())
    with TestClient(app) as test_client:
        yield test_client
