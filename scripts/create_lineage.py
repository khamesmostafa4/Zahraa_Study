#!/usr/bin/env python3
"""Maintainer-only CI step: create a public signing proof, never a private-key artifact."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

REPO_ID = "1495408061"
LEGACY_COMMIT = "4b9f6dba15be194ae260e5dbd29d757522742a2f"
LEGACY_TAG = "v0.21.1"
LEGACY_APK = "yalla-mozakra-0.21.1.apk"


def run(args, *, env=None, capture=False):
    return subprocess.run(args, env=env, stdout=subprocess.PIPE if capture else None,
                          check=True).stdout


def gradle_value(content, prop):
    match = re.search(r"\b" + prop + r"\s+(['\"])(.*?)\1", content)
    if not match:
        raise SystemExit(f"Missing legacy signing setting: {prop}")
    return match.group(2)


def fingerprint(path, alias, pass_env, env):
    cert = run(["keytool", "-exportcert", "-alias", alias, "-keystore", str(path),
                "-storepass:env", pass_env], env=env, capture=True)
    return hashlib.sha256(cert).hexdigest()


def main():
    required = ("NEW_KEYSTORE_BASE64", "NEW_STORE_PASS", "NEW_KEY_ALIAS", "NEW_KEY_PASS",
                "NEW_CERT_SHA256", "ANDROID_HOME", "GITHUB_REPOSITORY", "GITHUB_REPOSITORY_ID", "GITHUB_REF")
    if any(not os.environ.get(k) for k in required):
        raise SystemExit("Missing signing secrets or runner configuration.")
    if os.environ["GITHUB_REPOSITORY_ID"] != REPO_ID or os.environ["GITHUB_REF"] != "refs/heads/main":
        raise SystemExit("Only the canonical main branch may run this signing setup.")
    expected = os.environ["NEW_CERT_SHA256"].replace(":", "").lower()
    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise SystemExit("Invalid new certificate fingerprint.")
    signer = str(Path(os.environ["ANDROID_HOME"]) / "build-tools/34.0.0/apksigner")

    # Read the exact historical archive without extracting arbitrary files.
    # The original key is already exposed and is used once to prove succession.
    archive_bytes = run(["git", "show", f"{LEGACY_COMMIT}:project.zip"], capture=True)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        old_key_bytes = archive.read("app/study.keystore")
        old_gradle = archive.read("app/build.gradle").decode("utf-8")
    old_alias = gradle_value(old_gradle, "keyAlias")
    env = dict(os.environ, OLD_STORE_PASS=gradle_value(old_gradle, "storePassword"),
               OLD_KEY_PASS=gradle_value(old_gradle, "keyPassword"))

    destination = Path("lineage-output")
    destination.mkdir(mode=0o700, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="yallastudy-lineage-") as folder:
        temp = Path(folder)
        old_key = temp / "legacy.keystore"
        new_key = temp / "new.p12"
        old_key.write_bytes(old_key_bytes)
        new_key.write_bytes(base64.b64decode(os.environ["NEW_KEYSTORE_BASE64"], validate=True))
        old_key.chmod(0o600)
        new_key.chmod(0o600)
        old_hash = fingerprint(old_key, old_alias, "OLD_STORE_PASS", env)
        new_hash = fingerprint(new_key, env["NEW_KEY_ALIAS"], "NEW_STORE_PASS", env)
        if new_hash != expected or new_hash == old_hash:
            raise SystemExit("New key does not match the intended certificate or is not distinct.")

        run(["gh", "release", "download", LEGACY_TAG, "--repo", os.environ["GITHUB_REPOSITORY"],
             "--pattern", LEGACY_APK, "--dir", str(temp)])
        report = run([signer, "verify", "--print-certs", "--min-sdk-version", "33",
                      str(temp / LEGACY_APK)], capture=True).decode(errors="replace")
        match = re.search(r"Signer #1 certificate SHA-256 digest:\s*([a-fA-F0-9]+)", report)
        if not match or match.group(1).lower() != old_hash:
            raise SystemExit("Historic key does not match the published release; stopped.")
        print("Historic key verified against the published APK.")

        run([signer, "rotate", "--out", str(destination / "lineage.bin"),
             "--old-signer", "--ks", str(old_key), "--ks-key-alias", old_alias,
             "--ks-pass", "env:OLD_STORE_PASS", "--key-pass", "env:OLD_KEY_PASS",
             "--set-installed-data", "true", "--set-shared-uid", "false",
             "--set-permission", "false", "--set-rollback", "false", "--set-auth", "false",
             "--new-signer", "--ks", str(new_key), "--ks-key-alias", env["NEW_KEY_ALIAS"],
             "--ks-pass", "env:NEW_STORE_PASS", "--key-pass", "env:NEW_KEY_PASS"], env=env)
        # Artifact contains only the public certificate proof and public hashes.
        (destination / "certificates.json").write_text(json.dumps({
            "legacy_sha256": old_hash, "new_sha256": new_hash
        }, indent=2) + "\n", encoding="utf-8")
    print("Successfully generated the public signing certificate lineage.")


if __name__ == "__main__":
    main()
