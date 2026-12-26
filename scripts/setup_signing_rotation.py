#!/usr/bin/env python3
"""One-time local setup. The new private key stays outside the Git checkout.

Requires Python 3, Git, JDK/keytool, Android SDK Build Tools 34+, and GitHub CLI
authenticated as the repository owner. Passwords are never printed or stored
in source control. You choose and retain the new keystore passphrase.
"""
import base64
import getpass
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

REPO_ID = 1495408061
REPO = "khamesmostafa4/Zahraa_Study"
LEGACY_COMMIT = "4b9f6dba15be194ae260e5dbd29d757522742a2f"
OLD_RELEASE = "v0.21.1"
OLD_APK = "yalla-mozakra-0.21.1.apk"
ALIAS = "yallastudy-release"
ROOT = Path(__file__).resolve().parents[1]
BACKUP = Path.home() / "YallaStudy-signing-backup"


def exe(name, java=False):
    if java and os.environ.get("JAVA_HOME"):
        p = Path(os.environ["JAVA_HOME"]) / "bin" / (name + (".exe" if os.name == "nt" else ""))
        if p.is_file():
            return str(p)
    path = shutil.which(name)
    if path:
        return path
    raise SystemExit(f"Required tool not found: {name}")


def apksigner(java):
    roots = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT")]
    if os.environ.get("LOCALAPPDATA"):
        roots.append(str(Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk"))
    roots += [str(Path.home() / "Android/Sdk"), str(Path.home() / "Library/Android/sdk")]
    for folder in filter(None, roots):
        build_tools = Path(folder) / "build-tools"
        matches = []
        for jar in build_tools.glob("*/lib/apksigner.jar"):
            version = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", jar.parent.parent.name)
            if version and int(version.group(1)) >= 34:
                matches.append((tuple(map(int, version.groups())), jar))
        if matches:
            return [java, "-jar", str(max(matches)[1])]
    raise SystemExit("Install Android SDK Build Tools 34.0.0 or newer via Android Studio SDK Manager.")


def run(args, *, env=None, capture=False, data=None):
    return subprocess.run(args, cwd=ROOT, env=env, input=data,
                          stdout=subprocess.PIPE if capture else None, check=True).stdout


def gradle_value(content, prop):
    match = re.search(r"\b" + prop + r"\s+(['\"])(.*?)\1", content)
    if not match:
        raise SystemExit(f"Could not locate historic {prop}. No secrets have been changed.")
    return match.group(2)


def main():
    global REPO
    git, gh = exe("git"), exe("gh")
    java, keytool = exe("java", True), exe("keytool", True)
    signer = apksigner(java)
    run([gh, "auth", "status"])
    import json
    metadata = json.loads(run([gh, "api", f"repos/{REPO}"], capture=True))
    if metadata["id"] != REPO_ID:
        raise SystemExit("Repository identity mismatch.")
    REPO = metadata["full_name"]
    # Fail before generating a key if the configured account lacks repository access.
    auth = run([gh, "repo", "view", REPO, "--json", "viewerPermission", "--jq", ".viewerPermission"], capture=True)
    if auth.strip() != b"ADMIN":
        raise SystemExit("Use the GitHub account with admin access to the YallaStudy repository.")

    raw = run([git, "show", f"{LEGACY_COMMIT}:project.zip"], capture=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        old_key_bytes = archive.read("app/study.keystore")
        old_gradle = archive.read("app/build.gradle").decode()
    old_alias = gradle_value(old_gradle, "keyAlias")
    env = dict(os.environ, OLD_STORE_PASS=gradle_value(old_gradle, "storePassword"),
               OLD_KEY_PASS=gradle_value(old_gradle, "keyPassword"))
    print("Verifying the historic key against the last published APK...", flush=True)
    with tempfile.TemporaryDirectory(prefix="yallastudy-rotation-") as folder:
        temp = Path(folder)
        old_key = temp / "legacy.keystore"
        old_key.write_bytes(old_key_bytes)
        old_key.chmod(0o600)
        old_cert = run([keytool, "-exportcert", "-alias", old_alias, "-keystore", str(old_key),
                        "-storepass:env", "OLD_STORE_PASS"], env=env, capture=True)
        old_hash = hashlib.sha256(old_cert).hexdigest()
        run([gh, "release", "download", OLD_RELEASE, "--repo", REPO, "--pattern", OLD_APK,
             "--dir", str(temp)])
        # Verify the published APK, not just the archived development key.
        output = run(signer + ["verify", "--print-certs", "--min-sdk-version", "33",
                               str(temp / OLD_APK)], capture=True).decode(errors="replace")
        match = re.search(r"Signer #1 certificate SHA-256 digest:\s*([a-fA-F0-9]+)", output)
        if not match or match.group(1).lower() != old_hash:
            raise SystemExit("The historic key does not match the release APK. Signing setup stopped.")

        print(f"Verified legacy certificate SHA-256: {old_hash}")
        BACKUP.mkdir(mode=0o700, parents=True, exist_ok=True)
        new_key = BACKUP / "yallastudy-release.p12"
        lineage = BACKUP / "yallastudy-lineage.bin"
        if new_key.exists():
            password = getpass.getpass("Enter passphrase for existing new keystore: ")
        else:
            print("Choose a passphrase (at least 16 characters). Save it separately in a password manager.")
            password = getpass.getpass("New keystore passphrase: ")
            if len(password) < 16 or getpass.getpass("Confirm passphrase: ") != password:
                raise SystemExit("Passphrase is too short or does not match.")
        env["NEW_STORE_PASS"] = password
        if not new_key.exists():
            run([keytool, "-genkeypair", "-storetype", "PKCS12", "-keystore", str(new_key),
                 "-alias", ALIAS, "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000",
                 "-dname", "CN=YallaStudy Distribution", "-storepass:env", "NEW_STORE_PASS",
                 "-keypass:env", "NEW_STORE_PASS"], env=env)
            new_key.chmod(0o600)
        new_cert = run([keytool, "-exportcert", "-alias", ALIAS, "-keystore", str(new_key),
                        "-storepass:env", "NEW_STORE_PASS"], env=env, capture=True)
        new_hash = hashlib.sha256(new_cert).hexdigest()
        if new_hash == old_hash:
            raise SystemExit("The new key must be different from the legacy key.")

        staged = temp / "lineage.bin"
        run(signer + ["rotate", "--out", str(staged),
                      "--old-signer", "--ks", str(old_key), "--ks-key-alias", old_alias,
                      "--ks-pass", "env:OLD_STORE_PASS", "--key-pass", "env:OLD_KEY_PASS",
                      "--set-installed-data", "true", "--set-shared-uid", "false",
                      "--set-permission", "false", "--set-rollback", "false", "--set-auth", "false",
                      "--new-signer", "--ks", str(new_key), "--ks-key-alias", ALIAS,
                      "--ks-pass", "env:NEW_STORE_PASS", "--key-pass", "env:NEW_STORE_PASS"], env=env)
        shutil.copyfile(staged, lineage)
        lineage.chmod(0o600)

    print(f"New public certificate SHA-256: {new_hash}")
    print(f"Your new keystore and lineage backup are in: {BACKUP}")
    print("Back up both files and keep the passphrase safe. Do NOT commit or share the keystore.")
    if input(f"Type SETUP to store the new signing credentials in {REPO} Actions Secrets: ") != "SETUP":
        print("Not uploaded. The local backup remains available.")
        return
    secrets = {
        "ANDROID_KEYSTORE_BASE64": base64.b64encode(new_key.read_bytes()),
        "ANDROID_KEYSTORE_PASSWORD": password.encode(),
        "ANDROID_KEY_ALIAS": ALIAS.encode(),
        "ANDROID_KEY_PASSWORD": password.encode(),
        "ANDROID_LINEAGE_BASE64": base64.b64encode(lineage.read_bytes()),
        "ANDROID_SIGNING_CERT_SHA256": new_hash.encode(),
    }
    # Gate publishing until the owner completes a real-device update test.
    run([gh, "variable", "set", "ANDROID_ROTATION_APPROVED", "--repo", REPO, "--body", "false"])
    for name, value in secrets.items():
        run([gh, "secret", "set", name, "--repo", REPO], data=value)
    print("Signing secrets configured. Automatic publishing remains gated pending a device migration test.")
    print(f"Run: gh workflow run build.yml --repo {REPO} --ref main -f mode=preview")


if __name__ == "__main__":
    main()
