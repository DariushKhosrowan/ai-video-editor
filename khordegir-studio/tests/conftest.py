"""Every test gets its own settings folder: the Studio's prefs/state store (khordegir.prefs_store) must never write to
the real ~/.khordegir of whoever runs the suite, and tests must not see each other's settings."""
import pytest


@pytest.fixture(autouse=True)
def _isolated_config_dir(tmp_path_factory, monkeypatch, request):
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path_factory.mktemp("khordegir-config")))
    # the app-level Google sign-in setup (config/google_oauth_client.json, KHORDEGIR_GOOGLE_CLIENT*) of whoever runs the
    # suite must not leak in; and the first-run welcome card must not cover the Studio page in the browser tests
    monkeypatch.setenv("KHORDEGIR_APP_CONFIG_DIR", str(tmp_path_factory.mktemp("khordegir-app-config")))
    for k in ("KHORDEGIR_GOOGLE_CLIENT", "KHORDEGIR_GOOGLE_CLIENT_ID", "KHORDEGIR_GOOGLE_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("KHORDEGIR_NO_WELCOME", "1")
    # the resilient network layer (khordegir/net.py) waits 2, 4, 8 … s between retries on a real weak line; the suite
    # does not (tests of the backoff itself use net.Backoff directly)
    monkeypatch.setenv("KHORDEGIR_NET_BACKOFF", "0")
    # uploads run as a child of the Studio in the suite (the export / upload tests fake `python -m khordegir`); the
    # background uploader has its own tests (test_upload_worker.py), which turn it on
    monkeypatch.setenv("KHORDEGIR_UPLOAD_WORKER", "0")
    # exports likewise run as a child of the Studio here; test_export_worker.py turns the background exporter on
    monkeypatch.setenv("KHORDEGIR_EXPORT_WORKER", "0")
    # exports encode on the CPU in the suite (no GPU probe per test, the same bytes on every machine);
    # test_perf.py drives the GPU policy with a mocked probe
    monkeypatch.setenv("KHORDEGIR_PERF_MODE", "cpu")
    # the natural Kokoro reader (offline_tts) would download 120 MB into the real ~/.cache on first use; the suite keeps it
    # out (its own tests have "kokoro" in their name and point KHORDEGIR_KOKORO_DIR at a model folder)
    monkeypatch.setenv("KHORDEGIR_KOKORO_DIR", str(tmp_path_factory.mktemp("khordegir-kokoro")))
    if "kokoro" not in request.node.name:
        monkeypatch.setenv("KHORDEGIR_NO_KOKORO", "1")
