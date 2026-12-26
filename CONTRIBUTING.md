# Contributing to YallaStudy

Thanks for helping improve the project.

1. Check the existing issues before opening a new one.
2. Create a focused branch from `main`, for example `fix/widget-progress` or `feat/study-planner`.
3. Make small changes and keep the existing application ID and Arabic UI behavior intact.
4. Run `python3 scripts/check_project.py` and `gradle assembleDebug` after fetching PDF.js with `bash scripts/fetch-pdfjs.sh`.
5. Test affected screens on Android and include device/API details in your pull request.
6. Open a pull request against `main`. Describe the problem, the solution, and what was tested.

Use descriptive commit subjects such as `fix: handle empty shared file` or `docs: update build instructions`.

Never commit signing keys, API tokens, personal study files, generated APKs, or local SDK settings. For a security issue, follow [SECURITY.md](SECURITY.md) rather than posting credentials or exploit details publicly.
