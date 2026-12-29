"""steps.download: an interrupted download continues with an HTTP Range request (the .part file is kept), the result
is size + SHA-256 checked and moved into place atomically; a wrong file is never kept."""
import hashlib
import http.server
import os
import threading

import pytest

from khordegir import steps as st

DATA = os.urandom(3 * 1024 * 1024 + 123)


class H(http.server.BaseHTTPRequestHandler):
    drops = 0
    ranges = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        rng = self.headers.get("Range")
        H.ranges.append(rng)
        start = int(rng.split("=")[1].split("-")[0]) if rng else 0
        body = DATA[start:]
        self.send_response(206 if rng else 200)
        self.send_header("Content-Length", str(len(body)))
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{len(DATA) - 1}/{len(DATA)}")
        self.end_headers()
        if H.drops > 0:  # the connection dies half way
            H.drops -= 1
            self.wfile.write(body[: len(body) // 2])
            self.wfile.flush()
            self.connection.shutdown(2)
            return
        self.wfile.write(body)


@pytest.fixture
def server(monkeypatch):
    for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    H.ranges = []
    yield f"http://127.0.0.1:{srv.server_address[1]}/file.bin"
    srv.shutdown()


def test_interrupted_download_resumes_with_range(server, tmp_path):
    H.drops = 1
    dest = tmp_path / "file.bin"
    seen = []
    st.download(server, dest, sha256=hashlib.sha256(DATA).hexdigest(), size=len(DATA), backoff=0,
                progress=lambda done, total, *a: seen.append((done, total)))
    assert dest.read_bytes() == DATA and not (tmp_path / "file.bin.part").exists()
    assert H.ranges[0] is None and H.ranges[1] and H.ranges[1].startswith("bytes=") and H.ranges[1] != "bytes=0-"
    assert seen[-1] == (len(DATA), len(DATA))


def test_partial_file_from_an_earlier_run_is_continued(server, tmp_path):
    dest = tmp_path / "file.bin"
    (tmp_path / "file.bin.part").write_bytes(DATA[:1000000])
    st.download(server, dest, sha256=hashlib.sha256(DATA).hexdigest(), size=len(DATA))
    assert dest.read_bytes() == DATA and H.ranges == ["bytes=1000000-"]


def test_checksum_mismatch_is_never_kept(server, tmp_path):
    with pytest.raises(RuntimeError, match="checksum mismatch"):
        st.download(server, tmp_path / "f.bin", sha256="0" * 64)
    assert not list(tmp_path.iterdir())


def test_already_downloaded_is_not_fetched_again(server, tmp_path):
    dest = tmp_path / "file.bin"
    dest.write_bytes(DATA)
    st.download(server, dest, sha256=hashlib.sha256(DATA).hexdigest(), size=len(DATA))
    assert H.ranges == []
