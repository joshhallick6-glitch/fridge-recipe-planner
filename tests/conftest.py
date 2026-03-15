import os
import sys

import pytest

# Ensure src/ is on the path for imports
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from app import create_app
from database import FridgeDatabase


@pytest.fixture
def db(tmp_path):
    db_path = str(tmp_path / "test.db")
    return FridgeDatabase(db_path=db_path)


@pytest.fixture
def app(tmp_path):
    db_path = str(tmp_path / "test.db")
    os.environ["FLASK_SECRET_KEY"] = "test-secret"
    application = create_app()
    application.config["db"] = FridgeDatabase(db_path=db_path)
    application.config["TESTING"] = True
    application.config["UPLOAD_FOLDER"] = str(tmp_path / "uploads")
    os.makedirs(application.config["UPLOAD_FOLDER"], exist_ok=True)
    return application


@pytest.fixture
def client(app):
    return app.test_client()
