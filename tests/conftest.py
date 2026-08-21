import pytest
import os
import tempfile
from fastapi.testclient import TestClient

@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temp_db.close()
    os.environ["DB_PATH"] = temp_db.name
    
    from app.main import app
    from app.database import init_db
    init_db()
    
    yield
    
    try:
        os.remove(temp_db.name)
    except Exception:
        pass

@pytest.fixture
def client():
    from app.main import app
    return TestClient(app)