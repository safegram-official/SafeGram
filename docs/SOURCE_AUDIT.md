# Source archive audit — SafeGram

**Audit date:** 2026-12-14  
**Scope:** static inspection of the five ZIP archives uploaded in this conversation. The archives were opened and their manifests, version files, Gradle configuration, licenses, selected source paths, and security-sensitive code were inspected. No untrusted source code was executed. This is not yet a full dependency or build audit.

## Executive decisions

1. Use Cherrygram as the single primary Android codebase candidate, but do not import the current ZIP as a build-ready project.
2. Do not merge the complete source trees of AyuGram, OctoGram, or TeleGyou. Their root licenses are GPL v2, while Cherrygram's own code is GPL v3-or-later with additional terms. Track licenses per component and reimplement feature concepts where direct code reuse is incompatible or unclear.
3. Treat NovaGram as a design/documentation reference only for now: its Android submodule is absent from the uploaded ZIP.
4. Do not port any hidden remote-wipe, owner-command, anti-repackaging, or silent analytics behavior from Cherrygram.
5. The first proposed feature is a local privacy quick switch, shown as the ghost icon beside the chat search field. It must not falsify Telegram read, typing, or online status.
6. VPN work remains out of scope. The TeleGyou proxy helper found in the archive is an MTProto proxy selector, not a device-wide VPN.

## Archive inventory

| Archive | Snapshot identifiers found in files | Contents | Build/source completeness |
|---|---|---:|---|
| Cherrygram-main (1).zip | Cherrygram 11.7.0; Telegram base 13.4.6; app version code 7422 | 9,600 files; 2,681 Java; 91 Kotlin | 28 Git submodules are empty/missing from ZIP. README also refers to an `Extra.kt` configuration file that is not present. Wrapper JAR exists. |
| AyuGram4A-rewrite.zip | AyuGram 9.6.6; code 3362 | 20,984 files; 2,332 Java | One proprietary submodule path is absent. Old toolchain: Gradle 7.5.1, AGP 7.4.2, compile SDK 33, NDK 21.4.7075529. |
| Novagram-main.zip | Parent repo points to Android branch `novagram/v12.9.2` and desktop branch `novagram/v7.0.9` | 28 files; no Java, Kotlin, XML, or native source | Both Android and desktop submodules are absent. This ZIP contains documentation/scripts, not the Android implementation. No root license file was included in this archive. |
| OctoGram-main.zip | OctoGram 3.4.3; Telegram base 12.2.6; code 3783 | 31,827 files; 3,089 Java; 603 Kotlin | Full source tree is present in the ZIP at a file-inventory level; build has not been attempted. Gradle 9.0.0, AGP 8.12.0, Kotlin 2.0.21. |
| Telegyou-master.zip | App version 13.4.0; code 7371 | 10,605 files; 2,595 Java; 745 Kotlin | 27 Git submodules are empty/missing from ZIP. Gradle wrapper 9.9.2. |

ZIP downloads do not contain Git commit SHAs. The exact upstream commits therefore still need to be pinned before producing a reproducible build.

## Per-project findings

### Cherrygram — primary base candidate

- Root license: GNU GPL v3 or later, plus `ADDITIONAL_TERMS.md`. These additional terms require a modified UI build to say it is based on Cherrygram and link to the original repository. They prohibit presenting the derivative as Cherrygram or using Cherrygram's name, logos, or app icon as the SafeGram brand.
- The additional terms apply to the Cherrygram package, its marked changes to other files, and Cherrygram artwork. Telegram and other third-party code retain their own licenses.
- The README requires a recursive clone with submodules, switching to `main_Reproducible_Builds`, supplying signing configuration, Firebase configuration, and the missing `Extra.kt` values. The supplied ZIP is from the main branch and does not contain 28 required submodule contents.
- Toolchain found: Gradle 9.9.2 wrapper, Android Gradle Plugin 9.5.2, Kotlin Gradle plugin 2.3.21, compile SDK 36, NDK 27.2.12479018, minimum SDK 24, Java 17.
- The `Extra.kt` file referenced by the README is absent from the ZIP. Its configured remote values cannot be audited from this archive and must not be guessed or copied from another build.

**High-priority security findings:**

- `CherrygramCoreConfig.kt`, `CherrygramChatsConfig.kt`, and `CherrygramPrivacyConfig.kt` each load the same configured Telegram message through `MessageLoader.loadMessageByLink(... Extra.TG_BLOCKED_URL ...)`.
- The returned message is passed to `AutoBackupUserAgent`, `KotlinFragmentsManager`, and `SamsungDatastore`. Those classes parse account identifiers and contain code paths that call Android's `ActivityManager.clearApplicationUserData()`; fallback paths attempt to log out accounts.
- `CommandsListener.kt` registers from `LaunchActivity` when a Firebase Remote Config flag allows it. It contains owner-targeted remote commands, including a block-list operation and commands that restart, update, or terminate/clear the app for selected accounts.
- `SamsungDatastore` also contains local filesystem/name checks and restart behavior. Whether every such check is active in the supplied build must be verified before removal.
- Cherrygram's startup path initializes its custom configs and the command listener. SafeGram must remove the remote-wipe and remote-command paths entirely, not merely hide a settings option.
- Crashlytics/Firebase and Cherrygram-specific channel-follow/donation components also need an explicit privacy/product decision. SafeGram must not inherit hidden analytics, remote feature gating, follow prompts, or donor locks by accident.

These findings are reasons to clean the upstream before producing a SafeGram build; they are not a claim that the upstream authors intended malicious behavior.

### AyuGram

- README describes it as an exteraGram fork with Telegraher patches. Features include Ghost Mode, edited/deleted message history, message filters, local Premium simulation, AyuSync, and other modifications.
- README explicitly describes its feature set as including Terms-of-Service-breaking behavior. Its Ghost Mode should not be ported.
- Root license is GNU GPL v2. The supplied ZIP has a missing proprietary submodule path. Treat its code as a reference only until file-level provenance and compatibility are reviewed.

### NovaGram

- The supplied archive contains a parent README, documentation, scripts, and two submodule declarations; it contains no Android Java/Kotlin source.
- The Android submodule is `https://github.com/confeden/novagram-android`, branch `novagram/v12.9.2`. This is the separate source archive needed for any code-level audit.
- Documentation describes Android PIN gating, a duress PIN, decoy UI, protected notifications, and local data handling. It also documents limitations: Android PIN gating is not equivalent to encrypting the Telegram message database; local deletion does not erase cloud copies or other devices; deletion is not guaranteed secure overwrite; some items are marked planned/assembled rather than tested.
- No code from NovaGram can be ported from the ZIP currently supplied.

### OctoGram

- The uploaded source snapshot is 3.4.3 / Telegram 12.2.6.
- The public GitHub releases page checked on 2026-12-14 already lists 3.6.1 as a newer release than the supplied ZIP. The newer release notes include background uploads, camera controls (quality, resolution, FPS, OIS/EIS, autofocus, noise reduction), Groq Whisper through Custom OpenAI, and an updated OpenRouter model picker. Release 3.6.0 introduced customizable bottom navigation, tab actions, and a Gemini/model-catalogue rewrite.
- Root license is GNU GPL v2. The 3.4.3 archive is useful for study but is not the newest feature reference. Obtain the 3.6.1 source before considering any OctoGram-specific port.

### TeleGyou

- The uploaded README lists Ghost Mode, custom badges, UI customization, and performance work.
- `GhostMode.java` intercepts Telegram request objects and blocks read-history/read-content/story-view, typing, and online-status requests according to local preferences. This is server-visible state tampering and will not be ported.
- `TelegyouFreeProxy.java` downloads public lists of MTProto proxy endpoints, probes them, and selects Telegram proxies. The archive has no `VpnService`, WireGuard, OpenVPN, sing-box, or tun2socks implementation. This is not a full-device VPN service and does not provide owned VPN servers.
- The `mod/` directory contains ordered shell patch modules. Its README lists modules for deleted-message storage/history, profile badges, UI, proxy UI, transcription, and related behavior; these scripts must be audited individually before use.
- Root license is GNU GPL v2. 27 Git submodules are missing from the ZIP.
- Both the Telegyou and OctoGram archives contain byte-identical JKS private-key files. The key is valid and its signing password is exposed in the project configuration. Do not reuse either file to sign SafeGram. Generate a new SafeGram release key and keep it outside Git.

## Telegram API constraints checked on 2026-12-14

Official terms: https://core.telegram.org/api/terms

- Section 1.4 explicitly prohibits tampering with read status, online/last-seen, typing status, and self-destructing content; it names Ghost Mode as an example. The SafeGram ghost icon will therefore control local screen privacy, not server-visible Telegram state.
- Section 1.5 restricts using Telegram-derived data for AI/ML training, development, enhancement, or deployment. AI analysis of Telegram chat content and voice messages is on hold pending an appropriate permission/legal review. Never silently send chat data to a provider.
- Sections 2.1–2.4 require the app's own API ID, clear disclosure of Telegram API use, and prohibit using the official Telegram logo as the app logo or naming the app as though it were Telegram.
- Section 3.3 requires support for official sponsored messages in channels. SafeGram may omit its own ads and promotional SDKs, but must not suppress official Telegram sponsored messages while claiming API compliance.

## Existing SafeGram GitLab project state

The inspected `safegram1/SafeGram-project` main branch is currently a small starter shell (16 tracked files): a Kotlin `MainActivity`, a C++20 library with a JNI bridge, Gradle configuration, and documentation. It does not yet contain a Telegram client, MTProto implementation, account login, custom UI engine, or the upstream Cherrygram tree. Its current app id is `com.safegram.app`, min SDK 26, and the repository has no Gradle wrapper. The shell should not be represented as a working Telegram client.

The build container has Java 21 but no installed Gradle command and no Android SDK/NDK environment. No APK build or device test has been performed.

## Safe integration sequence

1. Pin exact source commits and obtain complete Cherrygram submodule contents plus its missing configuration template.
2. Review file-level licenses and third-party notices. Do not use upstream release keystores, Firebase configuration, API credentials, or remote endpoints for SafeGram.
3. Remove remote account wipe, owner-command handling, forced channel follow, hidden feature gating, and nonessential analytics before any user-facing SafeGram build.
4. Establish and build an unmodified, reproducible Cherrygram baseline in a dedicated upstream branch.
5. Port a local privacy quick switch: ghost icon beside the chat search field; one tap enables/disables a local privacy screen; long press opens local privacy settings. Keep the existing section name “Privacy”.
6. Test the switch and settings on phone and tablet, then run regression tests for login, accounts, chat list, folders/organizers, search, sending/receiving messages, media, notifications, calls, and background behavior.
7. Port additional features one at a time after source, license, privacy, and performance review.

A visible setting is not proof of working functionality. Do not call a build complete until an APK has actually been built, installed, and tested.

## GitLab CI access status

- Shared runners are enabled in the project, but GitLab rejected pipeline creation with HTTP 400 and the message: "Identity verification is required in order to run CI jobs".
- No CI job ran. The temporary source-probe CI file was removed, so the branch does not retain an unverified pipeline configuration.
- A clean build remains blocked until a CI runner can be used or a local Android SDK/NDK build environment is available.
