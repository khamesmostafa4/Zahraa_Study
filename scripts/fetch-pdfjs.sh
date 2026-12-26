#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Version retained from the previous build pipeline.
version=3.11.174
assets=app/src/main/assets
mkdir -p "$assets"
for file in pdf.min.js pdf.worker.min.js; do
  tmp="$assets/.$file.tmp"
  trap 'rm -f "$tmp"' EXIT
  curl --fail --silent --show-error --location --retry 3 \
    "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/$version/$file" -o "$tmp"
  test -s "$tmp"
  mv "$tmp" "$assets/$file"
  trap - EXIT
done
