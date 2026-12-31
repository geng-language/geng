#!/usr/bin/env python3
"""sign-check.py on files signed with a certificate made here (docs/m4-windows.md §WN31).

    release/windows/test_sign_check.py FILE.exe|FILE.msi ...

Each FILE, unsigned, is signed by osslsigncode and has to pass. It has to be
refused with a byte of it changed before the signing, with a byte changed after,
unsigned, and signed by another certificate than the one asked for.
"""
import hashlib
import importlib.util
import ssl
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("sign_check", HERE / "sign-check.py")
sign_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sign_check)


def certificate(d: Path, name: str) -> str:
    """NAME.key and NAME.pem in D, for signing code; its SHA-1."""
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", f"/CN={name}",
                    "-addext", "extendedKeyUsage=codeSigning", "-keyout", d / f"{name}.key", "-out", d / f"{name}.pem"],
                   check=True, capture_output=True)
    return hashlib.sha1(ssl.PEM_cert_to_DER_cert((d / f"{name}.pem").read_text())).hexdigest().upper()


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__.split("\n\n")[1])
    tool, bad = sign_check.osslsigncode(), 0
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        ours, other = certificate(d, "ours"), certificate(d, "other")

        def signed(source: Path) -> Path:
            to = d / f"signed-{source.name}"
            to.unlink(missing_ok=True)
            subprocess.run([tool, "sign", "-certs", d / "ours.pem", "-key", d / "ours.key", "-h", "sha256", "-in", source, "-out", to],
                           check=True, capture_output=True)
            return to

        def changed(source: Path, name: str) -> Path:
            """SOURCE with one byte in its middle changed."""
            b = bytearray(source.read_bytes())
            b[len(b) // 2] ^= 0xFF
            to = d / f"{name}{source.suffix}"
            to.write_bytes(b)
            return to

        for given in map(Path, sys.argv[1:]):
            good = signed(given)
            for what, sent, back, thumb, passes in (
                ("signed", given, good, ours, True),
                ("changed before it was signed", given, signed(changed(given, "before")), ours, False),
                ("changed after it was signed", given, changed(good, "after"), ours, False),
                ("not signed", given, given, ours, False),
                ("signed by another", given, good, other, False),
            ):
                r = subprocess.run([sys.executable, HERE / "sign-check.py", sent, back, thumb, d / "ours.pem"], capture_output=True, text=True)
                right = (r.returncode == 0) == passes
                bad += not right
                print(f"{'ok  ' if right else 'FAIL'}  {given.name} {what}: {(r.stdout + r.stderr).strip()[:160]}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
