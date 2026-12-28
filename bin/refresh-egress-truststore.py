#!/usr/bin/env python3
"""Refresh egress MITM CA + JVM truststore when the CA rotates.

2026-12-28: bundle /run/hatch/egress-tls/ca-bundle.pem rotated at
03:12 (fingerprint DA58... -> 1D36...); the 00:39 truststore then
failed every https with PKIX "signature check failed" in apksim
(probe https=ERR, http=200) and F-Droid repo fetch died instantly.
Extract the "Hatch Sandbox Egress CA" cert from $SSL_CERT_FILE,
compare with runtime/linux-apk/egress-ca.pem, and on change rewrite
it and rebuild peter-truststore.jks (JDK cacerts + CA). Rewriting
egress-ca.pem newer also triggers bin/peter-vm's own rebuild check.
Fail-soft: prints a warning and exits 0 so callers still run.
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CA = ROOT / "runtime/linux-apk/egress-ca.pem"
TS = ROOT / "runtime/linux-apk/peter-truststore.jks"
JAVA = ROOT / "runtime/java"


def subject(pem: str) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(pem); p = f.name
    try:
        r = subprocess.run(["openssl", "x509", "-in", p, "-noout",
                            "-subject", "-fingerprint", "-sha256"],
                           capture_output=True, text=True, timeout=15)
        return r.stdout.strip()
    finally:
        os.unlink(p)


def main() -> int:
    bundle = os.environ.get("SSL_CERT_FILE", "")
    if not bundle or not Path(bundle).exists():
        print("egress-ca: no SSL_CERT_FILE bundle, keep existing")
        return 0
    certs = re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----",
                       Path(bundle).read_text(errors="ignore"), re.S)
    hatch = next((c + "\n" for c in certs
                  if "Hatch Sandbox Egress CA" in subject(c)), None)
    if not hatch:
        print("egress-ca: Hatch CA not in bundle, keep existing")
        return 0
    if CA.exists() and CA.read_text() == hatch and TS.exists():
        print("egress-ca: unchanged")
        return 0
    CA.parent.mkdir(parents=True, exist_ok=True)
    CA.write_text(hatch)
    cacerts, keytool = JAVA / "lib/security/cacerts", JAVA / "bin/keytool"
    if not (cacerts.exists() and keytool.exists()):
        print("egress-ca: refreshed pem, no JDK to rebuild truststore")
        return 0
    shutil.copy(cacerts, TS)
    r = subprocess.run([str(keytool), "-importcert", "-noprompt",
                        "-alias", "hatch-egress-ca", "-file", str(CA),
                        "-keystore", str(TS), "-storepass", "changeit"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        TS.unlink(missing_ok=True)
        print(f"egress-ca: keytool failed rc={r.returncode}")
        return 0
    print("egress-ca: rotated, truststore rebuilt:",
          subject(hatch).replace("\n", " "))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # fail-soft
        print(f"egress-ca: refresh error {e!r}, keep existing")
        sys.exit(0)
