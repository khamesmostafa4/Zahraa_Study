<div align="center">

<img src="app/src/main/res/mipmap-xxxhdpi/ic_launcher.png" alt="YallaStudy app icon" width="112">

# YallaStudy — يلا نذاكر

**Your study companion for Android.**

Organize your subjects, stay focused, track your progress, and study together — in one Arabic-first workspace.

[![Latest release](https://img.shields.io/github/v/release/khamesmostafa4/Zahraa_Study?style=flat-square&color=2E7D64)](https://github.com/khamesmostafa4/Zahraa_Study/releases/latest)
[![Build APK](https://github.com/khamesmostafa4/Zahraa_Study/actions/workflows/build.yml/badge.svg)](https://github.com/khamesmostafa4/Zahraa_Study/actions/workflows/build.yml)
[![Android 13+](https://img.shields.io/badge/Android-13%2B-34A853?style=flat-square&logo=android&logoColor=white)](#requirements)
[![Java 17](https://img.shields.io/badge/Java-17-ED8B00?style=flat-square)](#technology)

**[Download APK](https://github.com/khamesmostafa4/Zahraa_Study/releases/latest)** · [Features](#features) · [Build locally](#build-locally) · [Report an issue](https://github.com/khamesmostafa4/Zahraa_Study/issues/new/choose)

</div>

---

## Overview

YallaStudy is a personal study planner built for students who want to keep their learning materials, study sessions, goals, and exam dates in one Android app. Its Arabic interface combines a lightweight WebView front end with native Android capabilities.

<div dir="rtl" align="right">

يلا نذاكر هو تطبيق أندرويد لتنظيم المذاكرة: رتّب موادك ومحاضراتك، تابع وقت المذاكرة والتقدم، أضف المهام والامتحانات، وذاكر مع أصحابك من مكان واحد.

</div>

## Features

| Feature | What you can do |
| --- | --- |
| 📚 Study library | Organize subjects, lectures, PDFs, images, notes, and YouTube learning materials. |
| ⏱️ Focus sessions | Use timed or free-study sessions, breaks, weekly goals, and progress statistics. |
| 🗓️ Planning | Manage daily tasks, exam dates, reviews, and study reminders. |
| 🤝 Study together | Join study rooms, add friends, exchange messages, and see shared progress. |
| 🧠 AI study assistant | Connect your own supported Gemini or OpenAI API key; generate study questions and flashcards. |
| 📱 Android integration | Use the home-screen widget, system sharing, notifications, and in-app update checks. |
| 🎨 Personalization | Change the appearance, use dark mode, and export or restore local backups. |

Core study management uses local device storage. Online features, including shared study rooms, YouTube, AI, and update checks, require an internet connection. AI requests may incur costs with your selected provider.

## Installation

1. Open the [latest GitHub release](https://github.com/khamesmostafa4/Zahraa_Study/releases/latest).
2. Download the **yalla-mozakra-VERSION.apk** asset onto your Android device.
3. Open the APK and follow Android's installation prompts. Review the source before granting installation permission.
4. Launch **YallaStudy** and set up your profile.

New distribution releases use secure signing-key rotation for Android 13+. Export a backup before migrating an existing installation. The older published APKs remain available in [Releases](https://github.com/khamesmostafa4/Zahraa_Study/releases).

## Technology

| Layer | Stack |
| --- | --- |
| Native app | Android SDK, Java 17 |
| Interface | HTML, CSS, JavaScript, Android WebView |
| Document rendering | Android PdfRenderer, PDF.js |
| Storage & networking | LocalStorage, IndexedDB, SharedPreferences, HTTPS, MQTT over WebSocket |
| Build & delivery | Gradle, Android Gradle Plugin, GitHub Actions, GitHub Releases |

## Project structure

```text
Zahraa_Study/
├── app/
│   ├── build.gradle
│   └── src/main/
│       ├── AndroidManifest.xml
│       ├── java/com/study/corner/   # Android bridge, widget, reminders, installer
│       ├── assets/index.html      # Arabic-first study interface
│       └── res/                   # Android resources and app icon
├── docs/                         # Architecture and releasing guidance
├── scripts/                      # Dependency setup and source checks
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── workflows/build.yml        # Continuous integration
└── settings.gradle
```

See [architecture notes](docs/ARCHITECTURE.md) for a deeper technical overview. The repository rename to YallaStudy and signing migration are supported by the [one-time cloud setup](docs/RELEASING.md#recommended-windows-without-android-studio-or-java).

## Build locally

### Requirements

- Android 13 (API 33) or newer for new distribution releases; development debug builds retain Android 8.0+ support.
- JDK 17, Android SDK Platform 34, Gradle 8.9.
- Node.js and Python 3 for the source checks.
- Bash and curl for the pinned PDF.js dependency; Linux, macOS, or WSL/Git Bash on Windows.

### Quick start

```bash
git clone https://github.com/khamesmostafa4/Zahraa_Study.git
cd Zahraa_Study
bash scripts/fetch-pdfjs.sh
python3 scripts/check_project.py
gradle assembleDebug
```

If Android Studio asks for your Android SDK location, select the installed SDK. You can also set `ANDROID_HOME` or create an untracked `local.properties`.

The resulting debug APK is available at:

```text
app/build/outputs/apk/debug/app-debug.apk
```

Development APKs use the standard debug signing key and are not intended for updating published releases.

## Continuous integration

GitHub Actions validates the source, fetches PDF.js, builds the APK, and uploads a debug artifact for development. New Android 13+ distribution APKs are signed with the rotated key only, and published automatically once the maintainer has configured the new signing secrets and verified an in-place migration on a device. No existing release is overwritten.

- [Build runs & artifacts](https://github.com/khamesmostafa4/Zahraa_Study/actions)
- [Release guide](docs/RELEASING.md)
- [Contribution guide](CONTRIBUTING.md)
- [Security guidance](SECURITY.md)

---

<div align="center">

**YallaStudy · A student-focused Android project**

Maintained by [@khamesmostafa4](https://github.com/khamesmostafa4).

</div>
