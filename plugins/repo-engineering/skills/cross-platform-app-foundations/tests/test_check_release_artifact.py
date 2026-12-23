from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_release_artifact.py"
DIGEST = "ab" * 32


def run(py, tmp_path, subject="CN=Release", code=0, extra=()):
    fake = tmp_path / "apksigner.py"
    fake.write_text(f"print('Signer #1 certificate DN: {subject}')\n"
                    f"print('Signer #1 certificate SHA-256 digest: {DIGEST}')\nraise SystemExit({code})\n")
    apk = tmp_path / "app.apk"
    apk.write_bytes(b"x")
    return py(SCRIPT, apk, "--apksigner", fake, *extra)


def test_release_signer_passes(py, tmp_path):
    result = run(py, tmp_path, extra=("--sha256", DIGEST.upper()))
    assert result.returncode == 0, result.stdout


def test_debug_certificate_fails(py, tmp_path):
    result = run(py, tmp_path, subject="C=US, O=Android, CN=Android Debug")
    assert result.returncode == 1 and "debug certificate" in result.stdout


def test_unverifiable_apk_fails(py, tmp_path):
    result = run(py, tmp_path, code=1)
    assert result.returncode == 1 and "does not verify" in result.stdout


def test_unexpected_signer_fails(py, tmp_path):
    result = run(py, tmp_path, extra=("--sha256", "cd" * 32))
    assert result.returncode == 1 and "expected" in result.stdout


def test_missing_apk_fails(py, tmp_path):
    result = py(SCRIPT, tmp_path / "none.apk")
    assert result.returncode == 1 and "not found" in result.stdout
