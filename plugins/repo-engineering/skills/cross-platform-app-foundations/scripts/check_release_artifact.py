#!/usr/bin/env python3
"""Reject an APK that is unsigned or signed with the Android debug certificate.

Usage: check_release_artifact.py <app.apk> [--apksigner PATH] [--sha256 EXPECTED_CERT_DIGEST]

A release build can succeed and still be debug-signed, so check the artifact, not the build.
apksigner is taken from --apksigner, $APKSIGNER, PATH, or the newest $ANDROID_HOME build-tools.
Standard library only. Exit 1 on any failure.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_apksigner(explicit):
    found = explicit or os.environ.get("APKSIGNER") or shutil.which("apksigner")
    if found:
        return found
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    name = "apksigner.bat" if os.name == "nt" else "apksigner"
    tools = list(Path(sdk, "build-tools").glob(f"*/{name}")) if sdk else []
    version = lambda p: [int(n) for n in re.findall(r"\d+", p.parent.name)]
    return str(max(tools, key=version)) if tools else None


def check(apk, apksigner, expected=None):
    command = [sys.executable, apksigner] if apksigner.endswith(".py") else [apksigner]
    result = subprocess.run([*command, "verify", "--print-certs", str(apk)], capture_output=True, text=True, errors="replace")
    if result.returncode:
        return [f"signature does not verify: {(result.stderr or result.stdout).strip()}"]
    errors = []
    if "CN=Android Debug" in result.stdout:
        errors.append("signed with the Android debug certificate")
    digests = [d.lower() for d in re.findall(r"certificate SHA-256 digest: ([0-9a-fA-F]+)", result.stdout)]
    if not digests:
        errors.append("apksigner reported no certificate")
    elif expected and expected.replace(":", "").lower() not in digests:
        errors.append(f"signer is {digests[0]}, expected {expected}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--apksigner")
    parser.add_argument("--sha256", help="expected signer certificate digest")
    args = parser.parse_args()
    apksigner = find_apksigner(args.apksigner)
    if not args.apk.is_file():
        errors = [f"{args.apk} not found"]
    elif not apksigner:
        errors = ["apksigner not found: pass --apksigner or set ANDROID_HOME"]
    else:
        errors = check(args.apk, apksigner, args.sha256)
    print("FAIL release artifact:\n  - " + "\n  - ".join(errors) if errors else "PASS release artifact signature")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
