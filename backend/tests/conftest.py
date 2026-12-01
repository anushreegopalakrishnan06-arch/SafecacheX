import os
import sys
import tempfile
import shutil
import pytest

_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

# Isolate pytest SQLite DB and Chroma vector stores from the user's live workspace DB
_TEST_TMP_DIR = tempfile.mkdtemp(prefix="safecache_pytest_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TEST_TMP_DIR, 'test_safecache.db').replace(os.sep, '/')}"
os.environ["CHROMA_PERSIST_DIR"] = os.path.join(_TEST_TMP_DIR, "test_chroma_db")
os.environ["REQUIRE_ADMIN_AUTH"] = "false"


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_temp_dir():
    yield
    shutil.rmtree(_TEST_TMP_DIR, ignore_errors=True)
