# Building and releasing

## Development

Run the project checks and build with a standard debug key:

```bash
python3 scripts/check_project.py
bash scripts/fetch-pdfjs.sh
gradle assembleDebug
```

GitHub Actions also builds this APK for pull requests and pushes to main; signed distribution releases are separate.

## Distribution signing

A signing keystore and its credentials were previously bundled in the public project archive. The current source intentionally does not contain that key or its credentials. Historical copies may still be accessible; deletion from the current tree does not remediate the prior exposure. Treat the old key as compromised and decide on a signing-key migration before distributing further updates. Do not add it back to source control.

Configure a secure distribution key and these repository Actions secrets:

| Secret | Description |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | Base64-encoded keystore file |
| `ANDROID_KEYSTORE_PASSWORD` | Keystore password |
| `ANDROID_KEY_ALIAS` | Key alias |
| `ANDROID_KEY_PASSWORD` | Key password |

[Configure Actions secrets](https://github.com/khamesmostafa4/Zahraa_Study/settings/secrets/actions).

For a signed local build, use the last three values as environment variables and set `ANDROID_KEYSTORE_PATH` to the absolute path of the keystore.

Changing the signing certificate can prevent installing the new APK over an existing installation. Test migration and backup/restore before publishing a new signing identity. See [Android app signing](https://developer.android.com/studio/publish/app-signing).

## Release checklist

1. Increase `versionCode` and update `versionName` in `app/build.gradle`.
2. Match `APP_VERSION` in `app/src/main/assets/index.html` and update the in-app news list if appropriate.
3. Test a local build and manually verify the main study flows on a supported Android device.
4. Merge the reviewed changes to main.
5. When the required secrets are present, the workflow creates a new GitHub release and attaches `yalla-mozakra-VERSION.apk`. Without all secrets, the development build still runs and distribution publishing is skipped.
6. Confirm the APK is signed with the intended certificate and test installation/update on a device.

Existing releases are never silently overwritten by the workflow. To retry a failed publishing run, use [GitHub Actions](https://github.com/khamesmostafa4/Zahraa_Study/actions).

## Third-party dependency

The build fetches PDF.js 3.11.174 from cdnjs, as in the existing project. Keep the version pinned, evaluate upgrades alongside the PDF reader, and verify the upstream license and security status before public distribution. The app currently sets `isEvalSupported: false` when opening PDFs.
