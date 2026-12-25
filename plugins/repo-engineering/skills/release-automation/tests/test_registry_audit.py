import functools
import http.server
import importlib.util
import json
import threading
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "registry_audit.py"
spec = importlib.util.spec_from_file_location("registry_audit", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def doc(*pairs, latest=None):
    versions = {v: {} for v, _ in pairs}
    return {"versions": versions, "dist-tags": {"latest": latest or max((v for v, _ in pairs if "-" not in v), key=mod.key)}, "time": {v: t for v, t in pairs}}


def test_semver_order():
    ks = sorted(["1.10.0", "1.2.0", "1.0.0-rc.1", "1.0.0", "1.0.0-alpha", "0.9.9"], key=mod.key)
    assert ks == ["0.9.9", "1.0.0-alpha", "1.0.0-rc.1", "1.0.0", "1.2.0", "1.10.0"]


def test_clean_history_passes():
    d = doc(("0.1.0", "2026-01-01"), ("0.2.0", "2026-01-02"), ("1.0.0-rc.1", "2026-01-03"), ("1.0.0", "2026-01-04"))
    assert mod.audit({"a": d}, expect="1.0.0") == []


def test_a_lower_version_published_later_is_reported():
    d = doc(("1.0.0", "2026-01-01"), ("0.9.9", "2026-01-02"), latest="1.0.0")
    assert any("0.9.9 was published after 1.0.0" in p for p in mod.audit({"a": d}))


def test_latest_must_be_the_highest_stable_and_match_expect():
    d = doc(("1.0.0", "2026-01-01"), ("1.1.0", "2026-01-02"), latest="1.0.0")
    out = mod.audit({"a": d}, expect="1.1.0")
    assert any("highest stable version is 1.1.0" in p for p in out) and any("expected 1.1.0" in p for p in out)


def test_a_family_must_share_latest_and_versions():
    a = doc(("1.0.0", "2026-01-01"), ("1.1.0", "2026-01-02"))
    b = doc(("1.0.0", "2026-01-01"))
    out = mod.audit({"a": a, "b": b})
    assert any("`latest` differs" in p for p in out) and any("b lists different versions" in p for p in out)
    assert mod.audit({"a": a, "b": b}, family=False) == []


def test_fetch_reads_a_scoped_name_from_a_registry():
    docs = {"/@me%2Fpkg": doc(("1.0.0", "2026-01-01"))}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = docs.get(self.path)
            self.send_response(200 if body else 404)
            self.end_headers()
            self.wfile.write(json.dumps(body or {}).encode())

        def log_message(self, *a):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        got = mod.fetch(f"http://127.0.0.1:{server.server_address[1]}", "@me/pkg")
        assert got["dist-tags"]["latest"] == "1.0.0"
        assert mod.main(["@me/pkg", "--registry", f"http://127.0.0.1:{server.server_address[1]}", "--expect-version", "1.0.0"]) == 0
    finally:
        server.shutdown()
