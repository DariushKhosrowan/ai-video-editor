"""Every test gets its own settings folder: the Studio's prefs/state store (khordegir.prefs_store) must never write to
the real ~/.khordegir of whoever runs the suite, and tests must not see each other's settings."""
import pytest


@pytest.fixture(autouse=True)
def _isolated_config_dir(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path_factory.mktemp("khordegir-config")))
