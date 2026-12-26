#!/usr/bin/env bash
# CI test using disposable keys; no real credentials or historic keys are needed.
set -euo pipefail
: "${ANDROID_HOME:?Missing Android SDK path}"
signer="$ANDROID_HOME/build-tools/34.0.0/apksigner"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export TEST_PASSWORD="test-only-rotation-password"
for name in old new; do
  keytool -genkeypair -alias "$name" -storetype PKCS12 -keystore "$tmp/$name.p12" \
    -storepass:env TEST_PASSWORD -keypass:env TEST_PASSWORD -keyalg RSA -keysize 2048 \
    -validity 1000 -dname "CN=YallaStudy disposable $name" >/dev/null 2>&1
done
"$signer" rotate --out "$tmp/lineage.bin" \
  --old-signer --ks "$tmp/old.p12" --ks-key-alias old \
  --ks-pass env:TEST_PASSWORD --key-pass env:TEST_PASSWORD \
  --set-installed-data true --set-shared-uid false --set-permission false \
  --set-rollback false --set-auth false \
  --new-signer --ks "$tmp/new.p12" --ks-key-alias new \
  --ks-pass env:TEST_PASSWORD --key-pass env:TEST_PASSWORD

export ANDROID_KEYSTORE_PATH="$tmp/new.p12" ANDROID_LINEAGE_PATH="$tmp/lineage.bin"
export ANDROID_KEYSTORE_PASSWORD="$TEST_PASSWORD" ANDROID_KEY_PASSWORD="$TEST_PASSWORD" ANDROID_KEY_ALIAS=new
export ANDROID_SIGNING_CERT_SHA256=$(keytool -exportcert -alias new -keystore "$tmp/new.p12" \
  -storepass:env TEST_PASSWORD | sha256sum | cut -d' ' -f1)
# Prove the pipeline can sign with only the new key and the public lineage.
rm "$tmp/old.p12"
bash scripts/sign_apk.sh app/build/outputs/apk/release/app-release-unsigned.apk "$tmp/rotation-test.apk"
