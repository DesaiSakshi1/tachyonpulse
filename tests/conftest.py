import pytest


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Every test gets its own empty database, never the real one."""
    monkeypatch.setenv("TACHYONPULSE_DB", str(tmp_path / "test.db"))
