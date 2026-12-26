# Building and releasing

## Development builds

Development debug builds support Android 8.0 (API 26) and newer, and use the standard debug key. They are not for updating a published installation. Debug builds use the distinct application ID `com.study.corner.preview` and appear as **YallaStudy Test**. They can be installed alongside the official app.

```bash
python3 scripts/check_project.py
bash scripts/fetch-pdfjs.sh
gradle assembleDebug
```

## Secure distribution: Android 13 and newer

The historic signing key was exposed in a public archive. New distribution APKs target Android 13+ (minimum API 33), as the current devices all run Android 13 or newer. This avoids using the exposed key to sign any future APK.

The one-time proof-of-rotation lineage links the previous signing certificate to the new certificate. It permits installed data to carry forward, and disables the old certificate's rollback, shared-UID, signature-permission and authentication capabilities. This does not undo past exposure: anyone who obtained the old private key may have been able to sign an APK before migration.

The signing script uses APK Signature Scheme v3 with the lineage and signs only with the new key. The release APK has minSdk 33; Android 13+ supports v3, so an old-key fallback for earlier devices is unnecessary. [Android signing scheme v3](https://source.android.com/docs/security/features/apksigning/v3) · [apksigner reference](https://developer.android.com/tools/apksigner).

## One-time setup (maintainer only)

### Recommended: Windows, without Android Studio or Java

Install [GitHub CLI](https://cli.github.com/) and Python 3. In PowerShell:

```powershell
winget install --id GitHub.cli -e
```

Restart PowerShell after installation, then:

```powershell
gh auth login
py -m pip install cryptography
$script = "$env:USERPROFILE\Downloads\setup_signing_cloud.py"
Invoke-WebRequest "https://raw.githubusercontent.com/khamesmostafa4/Zahraa_Study/main/scripts/setup_signing_cloud.py" -OutFile $script
py $script
```

The script uses the repository's stable numeric ID to identify the same repository and asks you to confirm renaming it to **YallaStudy**. Existing releases, stars and history are retained. The app's previous repository URL is migrated in 0.21.2; use the migration preview installer manually for the first upgrade.

It generates the encrypted new keystore on your computer and stores it using GitHub CLI secrets, then runs `Prepare signing lineage` on GitHub. The runner verifies the previous signed release and generates the public certificate lineage; the local script downloads only that public proof, stores it as a secret and starts the signed preview build. No local Android SDK is needed.

### Alternative: local SDK setup

If you already have JDK 17, Git, and Android SDK Build Tools 34+ installed, clone the repository and run `python scripts/setup_signing_rotation.py`.

The script verifies the old signing certificate against the actual last release, creates a new encrypted keystore and lineage, and uploads only the following credentials to [GitHub Actions Secrets](https://github.com/khamesmostafa4/Zahraa_Study/settings/secrets/actions) after your confirmation:

| Setting | Purpose |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | New keystore (base64) |
| `ANDROID_KEYSTORE_PASSWORD` | New store passphrase |
| `ANDROID_KEY_ALIAS` | New key alias |
| `ANDROID_KEY_PASSWORD` | New key passphrase |
| `ANDROID_LINEAGE_BASE64` | Certificate rotation proof |
| `ANDROID_SIGNING_CERT_SHA256` | Expected new certificate fingerprint |

Save the local `YallaStudy-signing-backup` folder somewhere secure and keep the passphrase in your password manager. Never upload the backup directory or either keystore to source control. The setup also disables release publishing until real-device testing is complete. Do not lose the new key.

## Preview and verify the real migration

1. Export a backup from the currently installed YallaStudy app.
2. The cloud setup automatically starts a preview. If needed, manually restart it from the renamed repository:
   ```bash
   gh workflow run build.yml --repo khamesmostafa4/YallaStudy --ref main -f mode=preview
   ```
3. Open the [Actions runs](https://github.com/khamesmostafa4/Zahraa_Study/actions), download the `migration-preview-signed-apk` artifact, and extract the APK.
4. On an Android 13+ device that has the previous official release installed, **install the preview APK over the existing app without uninstalling it**. Alternatively, use `adb install -r path/to/preview.apk`. If Android rejects the update, stop; do not uninstall or grant publishing approval.
5. Confirm that existing study files/settings survived, the app opens normally, and the update mechanism still works. Backups are precautionary, not a substitute for testing.
6. Once the device migration is confirmed, enable automatic distribution and publish the tested version:

   ```bash
   gh variable set ANDROID_ROTATION_APPROVED --repo khamesmostafa4/YallaStudy --body true
   gh workflow run build.yml --repo khamesmostafa4/YallaStudy --ref main -f mode=publish
   ```

## Automatic test pre-releases

Successful pushes to versioned branches (`feature/v*` and `release/v*`) automatically publish the isolated debug APK in [Releases](https://github.com/khamesmostafa4/YallaStudy/releases) under a unique tag such as `v0.22.0-preview.62`. When main builds successfully but has no official release for that version, the same workflow publishes a test pre-release. The release job verifies the APK package ID and signature. Pull request runs only build and test.

Pre-releases are never marked Latest, and the production app's latest-release check does not select them. The official release process and signing-rotation approval still apply. GitHub-hosted runners may use different debug signing keys across builds. Export a backup from YallaStudy Test before replacing a test build if Android rejects its signature. Never uninstall the official app to install a test build.

## Subsequent releases

1. Increase `versionCode` and `versionName` in `app/build.gradle`.
2. Match `APP_VERSION` in `app/src/main/assets/index.html`.
3. Merge changes to main after validation. The workflow runs source checks, builds a debug APK, verifies a disposable signing-key rotation, builds an Android 13+ distribution APK, signs with the new key, verifies its certificate and creates a new release.
4. Existing release tags are never silently overwritten. [GitHub Releases](https://github.com/khamesmostafa4/Zahraa_Study/releases).

Without all rotation secrets and migration approval, the workflow only builds and tests, without publishing. New releases do not need the old private key.

## Third-party dependency

The PDF rendering pipeline retains the existing pinned PDF.js 3.11.174 dependency. Review upstream licensing and security status, and test reader functionality before major upgrades. The app sets `isEvalSupported: false` when opening PDFs.
