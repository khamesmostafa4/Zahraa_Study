# Security

## Reporting a vulnerability

Please contact the maintainer privately with a concise description, affected version, and reproducible steps. Do not post secrets, personal data, or sensitive reproduction details in a public issue. Non-sensitive bugs can be reported using the normal issue tracker.

## Handling credentials

- Never commit API keys, GitHub tokens, signing keystores, or passwords.
- Use the Android signing secrets described in the [release guide](docs/RELEASING.md).
- A previous public project archive included signing material. Removing it from the current checkout does not remove historical copies or restore the key's confidentiality. New distribution APKs use proof-of-rotation for Android 13+ and must pass the device migration test before publishing.
- Shared study rooms use online brokers. Avoid sending confidential documents or credentials through the app.

No security audit or warranty is implied by these guidelines.
