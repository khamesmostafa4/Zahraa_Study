# Architecture

YallaStudy is a hybrid Android application. The Android activity serves the local HTML interface from a fixed HTTPS origin (`app.local`), so the WebView's local storage persists, without a separate HTTP server.

```mermaid
flowchart LR
    UI["Arabic WebView UI<br/>HTML · CSS · JavaScript"] <--> Bridge["MainActivity<br/>Android JS interface"]
    UI <--> Storage["LocalStorage / IndexedDB"]
    Bridge --> PDF["Native PDF renderer"]
    Bridge --> Widget["Study widget"]
    Bridge --> Reminders["Reminders & notifications"]
    Bridge --> Installer["Android package installer"]
    UI <--> Rooms["Online rooms / MQTT"]
    Bridge <--> Online["YouTube, AI & GitHub HTTPS APIs"]
```

## Code map

| Component | Responsibility |
| --- | --- |
| `MainActivity.java` | WebView, JavaScript bridge, document import/rendering, backup export, YouTube, AI, and update integration |
| `StudyWidget.java` | Weekly study progress and nearest exam on the home screen |
| `Reminder.java` | Study reminders, update notifications, and rescheduling after reboot |
| `InstallReceiver.java` | Android package installer callbacks and confirmation |
| `assets/index.html` | UI, study data, focus timers, room/chat state, quizzes, preferences, and browser storage |
| `res/` | Icons, widget layout, and other Android resources |

## Data and network boundaries

- Local subjects, files, and study preferences are stored on-device, including IndexedDB and LocalStorage.
- The Android bridge provides capabilities unavailable to a normal browser tab.
- Online rooms use public MQTT broker endpoints. Treat study-room information as shared rather than as a private, end-to-end encrypted channel.
- AI calls send selected content to the configured provider using the user's API key. Do not include sensitive files or secrets in prompts.
- GitHub release checks and APK downloads are associated with the configured repository.
- The YouTube player uses a separate WebView rather than the JavaScript bridge used by the study interface.

## Maintenance

Keep the application ID stable. Bump both the Gradle version name and the UI version together. Keep distribution signing keys out of source control, keep the primary WebView origin restrictions intact, and prefer small, testable changes.
