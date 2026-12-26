#!/usr/bin/env bash
# Sign only with the new key and its proof of rotation. No old key is used here.
set -euo pipefail

: "${ANDROID_KEYSTORE_PATH:?Missing keystore path}"
: "${ANDROID_KEYSTORE_PASSWORD:?Missing keystore password}"
: "${ANDROID_KEY_ALIAS:?Missing key alias}"
: "${ANDROID_KEY_PASSWORD:?Missing key password}"
: "${ANDROID_LINEAGE_PATH:?Missing signing lineage path}"
: "${ANDROID_SIGNING_CERT_SHA256:?Missing expected signing certificate SHA-256}"
: "${ANDROID_HOME:?Missing Android SDK path}"

tools="${ANDROID_HOME}/build-tools/34.0.0"
signer="$tools/apksigner"
input="${1:?Usage: sign_apk.sh unsigned.apk output.apk}"
output="${2:?Usage: sign_apk.sh unsigned.apk output.apk}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Enforce Android 13+ in the manifest, rather than silently signing for an
# unsupported legacy range. The APK signature scheme v3 can carry a lineage
# without requiring any legacy signing key.
min_sdk=$("$tools/aapt" dump badging "$input" | sed -n "s/^sdkVersion:'\([0-9]*\)'$/\1/p")
[[ "$min_sdk" == "33" ]] || { echo "Expected a distribution APK with minSdk 33"; exit 1; }
"$tools/zipalign" -f 4 "$input" "$tmp/aligned.apk"
"$signer" sign \
  --ks "$ANDROID_KEYSTORE_PATH" \
  --ks-key-alias "$ANDROID_KEY_ALIAS" \
  --ks-pass env:ANDROID_KEYSTORE_PASSWORD \
  --key-pass env:ANDROID_KEY_PASSWORD \
  --lineage "$ANDROID_LINEAGE_PATH" \
  --rotation-min-sdk-version 28 \
  --min-sdk-version 33 \
  --v1-signing-enabled false \
  --v2-signing-enabled false \
  --v3-signing-enabled true \
  --out "$output" "$tmp/aligned.apk"

# Validate the actual signer and signature, not merely the existence of an APK.
report=$("$signer" verify --verbose --print-certs --min-sdk-version 33 "$output")
actual=$(printf '%s\n' "$report" | sed -n 's/^Signer #1 certificate SHA-256 digest: //p' | tr '[:upper:]' '[:lower:]')
expected=$(printf '%s' "$ANDROID_SIGNING_CERT_SHA256" | tr -d ':' | tr '[:upper:]' '[:lower:]')
if [[ ! "$expected" =~ ^[a-f0-9]{64}$ || "$actual" != "$expected" ]]; then
  echo 'APK signer does not match the configured new certificate.'
  rm -f "$output"
  exit 1
fi
printf '%s\n' "$report"
echo 'Verified rotated APK and expected certificate for Android 13+.'
