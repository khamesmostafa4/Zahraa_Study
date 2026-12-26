#!/usr/bin/env python3
"""One-time maintainer setup without Android Studio or a local JDK.

Requires Python 3, cryptography and the authenticated GitHub CLI. The new
encrypted PKCS#12 keystore stays on the owner's computer and in Actions Secrets.
The GitHub runner creates only the public certificate lineage as an artifact.
"""
import base64
from datetime import datetime, timedelta, timezone
import getpass
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import time

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID
except ImportError:
    raise SystemExit("Install the required package with: python -m pip install cryptography")

REPO_ID = 1495408061
DESIRED_NAME = "YallaStudy"
OWNER = "khamesmostafa4"
ALIAS = "yallastudy-release"
BACKUP = Path.home() / "YallaStudy-signing-backup"
CREDENTIAL_NAMES = {
    "ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS",
    "ANDROID_KEY_PASSWORD", "ANDROID_SIGNING_CERT_SHA256", "ANDROID_LINEAGE_BASE64",
}


def run(gh, *args, capture=False, data=None):
    return subprocess.run([gh, *args], check=True, input=data,
                          stdout=subprocess.PIPE if capture else None).stdout


def create_or_load_key(path):
    if path.exists():
        password = getpass.getpass("Passphrase for your existing YallaStudy keystore: ")
        try:
            private, cert, _ = pkcs12.load_key_and_certificates(path.read_bytes(), password.encode())
        except ValueError:
            raise SystemExit("Unable to open the existing backup. No credentials changed.")
        if private is None or cert is None:
            raise SystemExit("Backup is missing its private key or certificate.")
    else:
        print("Choose a strong passphrase (at least 16 printable ASCII characters). Keep it in your password manager.")
        password = getpass.getpass("New keystore passphrase: ")
        if len(password) < 16 or not password.isascii() or not password.isprintable() or getpass.getpass("Confirm passphrase: ") != password:
            raise SystemExit("Passphrase is too short or does not match.")
        private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        now = datetime.now(timezone.utc)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "YallaStudy Distribution")])
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(private.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=10000))
                .sign(private, hashes.SHA256()))
        key_bytes = pkcs12.serialize_key_and_certificates(
            ALIAS.encode(), private, cert, None,
            serialization.BestAvailableEncryption(password.encode()))
        # Fail instead of replacing a pre-existing signing identity.
        with path.open("xb") as handle:
            handle.write(key_bytes)
        path.chmod(0o600)
    return password, cert.fingerprint(hashes.SHA256()).hex()


def main():
    gh = shutil.which("gh")
    if not gh:
        raise SystemExit("Install GitHub CLI first: https://cli.github.com/")
    run(gh, "auth", "status")
    candidate = subprocess.run([gh, "api", f"repos/{OWNER}/{DESIRED_NAME}"],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    metadata = (json.loads(candidate.stdout) if candidate.returncode == 0 else
                json.loads(run(gh, "api", f"repos/{OWNER}/Zahraa_Study", capture=True)))
    if metadata["id"] != REPO_ID or metadata["owner"]["login"].lower() != OWNER or not metadata.get("permissions", {}).get("admin"):
        raise SystemExit("Sign in to the GitHub account with admin access to this repository.")
    repo = metadata["full_name"]
    if metadata["name"] != DESIRED_NAME:
        print(f"Rename {repo} to {OWNER}/{DESIRED_NAME}? Existing releases stay in the same repository.")
        print("The previous app's in-app installer may require a manual one-time migration APK install after renaming.")
        if input("Type RENAME to rename this repository: ") != "RENAME":
            raise SystemExit("Repository rename skipped; no signing credentials changed.")
        run(gh, "repo", "rename", DESIRED_NAME, "--repo", repo, "--yes")
        renamed = json.loads(run(gh, "api", f"repos/{OWNER}/{DESIRED_NAME}", capture=True))
        if renamed.get("name") != DESIRED_NAME or renamed.get("id") != REPO_ID:
            raise SystemExit("Unable to verify the rename. Signing setup stopped.")
        repo = renamed["full_name"]
        print(f"Verified repository rename: {repo}")
    approvals = json.loads(run(gh, "variable", "list", "--repo", repo, "--json",
                               "name,value", capture=True))
    if any(v["name"] == "ANDROID_ROTATION_APPROVED" and v["value"] == "true" for v in approvals):
        raise SystemExit("Migration was already approved; refusing to replace production signing credentials.")
    existing = json.loads(run(gh, "secret", "list", "--repo", repo, "--json", "name", capture=True))
    current = {item["name"] for item in existing}
    BACKUP.mkdir(mode=0o700, exist_ok=True)
    key = BACKUP / "yallastudy-release.p12"
    lineage = BACKUP / "yallastudy-lineage.bin"
    if current & CREDENTIAL_NAMES and not key.exists():
        raise SystemExit("Signing secrets already exist but there is no local key backup. Recover the existing key before continuing; no settings changed.")
    if key.exists() and (current & CREDENTIAL_NAMES):
        print("Existing signing credentials found. Only continue if this is their original keystore backup.")
        if input("Type REUSE to confirm: ") != "REUSE":
            return
    password, new_hash = create_or_load_key(key)
    print(f"New public certificate SHA-256: {new_hash}")
    print(f"Encrypted private keystore backup: {key}")
    print("Back up this file and retain its passphrase. Never commit it to GitHub.")
    if input(f"Type SETUP to upload the new signing credentials to {repo} Actions Secrets: ") != "SETUP":
        print("No signing credentials were uploaded.")
        return

    # Gate publication before adding or changing any signing material.
    run(gh, "variable", "set", "ANDROID_ROTATION_APPROVED", "--repo", repo, "--body", "false")
    credentials = {
        "ANDROID_KEYSTORE_BASE64": base64.b64encode(key.read_bytes()),
        "ANDROID_KEYSTORE_PASSWORD": password.encode(),
        "ANDROID_KEY_ALIAS": ALIAS.encode(),
        "ANDROID_KEY_PASSWORD": password.encode(),
        "ANDROID_SIGNING_CERT_SHA256": new_hash.encode(),
    }
    for name, value in credentials.items():
        run(gh, "secret", "set", name, "--repo", repo, data=value)

    setup_id = secrets.token_hex(8)
    run(gh, "workflow", "run", "prepare-lineage.yml", "--repo", repo,
        "--ref", "main", "-f", f"setup_id={setup_id}")
    print("Waiting for GitHub Actions to verify the previous release and create the lineage...")
    run_id = None
    for _ in range(30):
        recent = json.loads(run(gh, "run", "list", "--repo", repo, "--workflow",
                                "prepare-lineage.yml", "--limit", "20", "--json",
                                "databaseId,displayTitle", capture=True))
        found = next((item for item in recent
                      if item["displayTitle"] == f"Signing lineage setup {setup_id}"), None)
        if found:
            run_id = str(found["databaseId"])
            break
        time.sleep(3)
    if not run_id:
        raise SystemExit("The lineage run could not be located. Keep your backup and check GitHub Actions before retrying.")
    run(gh, "run", "watch", run_id, "--repo", repo, "--exit-status")

    with tempfile.TemporaryDirectory(prefix="yallastudy-proof-") as folder:
        run(gh, "run", "download", run_id, "--repo", repo,
            "--name", "public-signing-lineage", "--dir", folder)
        artifact = Path(folder)
        metadata = json.loads((artifact / "certificates.json").read_text())
        if metadata["new_sha256"] != new_hash:
            raise SystemExit("Lineage certificate fingerprint mismatch. Stopped.")
        proof = (artifact / "lineage.bin").read_bytes()
        if not proof:
            raise SystemExit("Empty signing lineage. Stopped.")
        lineage.write_bytes(proof)
        lineage.chmod(0o600)
        run(gh, "secret", "set", "ANDROID_LINEAGE_BASE64", "--repo", repo,
            data=base64.b64encode(proof))

    print("New key and certificate lineage setup complete. Publishing remains disabled.")
    print("Starting the signed migration preview. Test it over the existing app without uninstalling.")
    run(gh, "workflow", "run", "build.yml", "--repo", repo, "--ref", "main", "-f", "mode=preview")
    print(f"Download the migration-preview-signed-apk artifact: https://github.com/{repo}/actions")


if __name__ == "__main__":
    main()
