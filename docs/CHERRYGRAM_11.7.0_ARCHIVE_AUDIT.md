# Cherrygram 11.7.0 ZIP — SafeGram integration audit

Audit date: 2026-12-19.

## Artifacts compared

- New owner upload: `Cherrygram-11.7.0.zip`.
- Previous SafeGram upstream archive: `Cherrygram-8782f154836876fad2950ad4a818b2cfde5fad56.zip`.
- Both archives report the same Gradle version metadata:
  - `APP_VERSION_NAME_CHERRY=11.7.0`
  - `APP_VERSION_NAME=13.4.6`
  - `APP_VERSION_CODE=7422`
  - `APP_VERSION_CODE_SOURCE=7421`
- The new ZIP contains no release notes/changelog and no Git commit SHA. It therefore cannot be identified as a distinct tagged release solely from its filename.
- Relative to the earlier archive, 33 shared files changed, 7 files were added, and 12 files were removed from the ZIP.

## New or changed behavior found

1. **Message context-menu injection:** `CGMessageMenuInjector.kt` changes the menu-injection predicate from a hard-coded false expression to a real condition requiring the configured long-press mode, eligible message type, and supported chat context. This is a route toward activating the iOS-style context menu, not proof the whole menu is included in this archive.
2. **Glass-style popup:** `DialogsActivity.java` applies `GlassPopupBackground` to a popup. This is a visual menu/background enhancement.
3. **App data directory:** `ConnectionManagerDelegate.getFilesDirFixed()` prefers Android's actual `getDataDir()` rather than a hard-coded Cherrygram package path. This is useful for package rebranding.
4. **Feature gates:** `PremiumLicense.kt` declares `ios_message_menu`, `message_filters`, and `folders_at_bottom`. It unlocks them through Cherrygram's verified donation/marketplace lists.
5. **Feature-use reporting:** the new `DonatesManager.syncFeatureUsage()` path reports feature name, usage source, Telegram user ID and public username to the Cherrygram Firebase Crashlytics helper.
6. **Security / tamper checks:** additional code checks application files, file integrity, package signature and possible repackaging/modification signals; some of these paths record diagnostic details through Firebase Crashlytics.

## iOS-style functions: access status

**They are not free in this Cherrygram source.**

- The main blur/iOS message-menu switch is locked by `PremiumLicense.isFeatureUnlocked(FEATURE_IOS_MESSAGE_MENU)`.
- `PremiumLicense` checks Cherrygram verified donor or marketplace membership for this feature.
- The compact message-menu layout is also locked behind Cherrygram donation/marketplace status.
- The filter settings screen is gated by `FEATURE_MESSAGE_FILTERS`.
- This is Cherrygram's own client feature entitlement system, not the Telegram Premium subscription.

SafeGram product decision: implement an independent SafeGram-owned iOS-inspired context menu and local customization without Cherrygram donor/marketplace gates. Keep Telegram's server-side Premium restrictions unchanged; do not spoof or modify Telegram account entitlements.

## High-risk code not to import

The new archive adds remote account-control and local-data-destruction paths:

- `CommandsListener` registers for incoming messages. When enabled by remote config (default true), it accepts owner-originated commands including restart, update, app kill and a block-list command.
- The block-list command retrieves a remote Telegram message containing account IDs. If a local logged-in account ID appears in the list, the app calls Android `clearApplicationUserData()`; if that fails, it logs out active accounts.
- `CherrygramCoreConfig.init()` and `CherrygramPrivacyConfig.init()` each fetch a remote message from the configured blocked-list link, then call `AutoBackupUserAgent.woifwfwif4343()` or `SamsungDatastore.vpwogjigjjur232()`. Those routines compare logged-in account IDs with the remotely supplied list and may clear the app's local data without an in-app confirmation.
- `SamsungDatastore` also scans app data directories for marker files/directories, reports a `found_module` event, and restarts the app.
- These operations do not erase Telegram's cloud-side chats, but `clearApplicationUserData()` can wipe local app state, cached data and login state. A user can be forced to sign in again.
- The new ZIP contains Cherrygram Firebase configuration files for multiple Cherrygram package variants. They must never be copied into SafeGram.

SafeGram decision: do not port hidden owner-command listeners, remote block-list wipe behavior, automatic local-data clearing, marker-triggered restarts, donor enforcement, or Cherrygram analytics. Any SafeGram maintenance command or update system must be owner-controlled, cryptographically authenticated, documented, and must never wipe local user data remotely.

## Why this ZIP is not a drop-in SafeGram base

The archive's own `.gitignore` explicitly excludes source files that are still imported or referenced by other code, including:

- `Extra.kt` (the README says local values must be filled in there);
- `chats/ui/` (contains the message-menu helper/compact-view sources referenced by the remaining files);
- `chats/filters/MessagesFilterHelper.kt`;
- `preferences/tabs/MainTabsPreviewCell.java`;
- `core/ui/folders/FoldersHelper.kt`;
- multiple camera/round-video source files.

These are deliberately omitted from the ZIP and cannot be audited or ported from this upload alone. The visible settings screens do not prove that the private helper engines are available or complete. The filter screen still imports `MessagesFilterHelper`; the message menu and tab editor also depend on omitted helper files.

## Integration decision

- Do not move SafeGram's pinned upstream revision to this ZIP yet.
- Preserve the existing reproducible SafeGram base until the omitted helper sources are supplied or reimplemented in SafeGram, and the complete dependency tree can be built.
- Safe, independently reproducible UI ideas can be ported selectively after checking their complete source and license obligations.
- SafeGram's iOS-style client menu, local message filters and bottom-tab editor are intended to be free SafeGram features, but they must be implemented and device-tested before being called available.
- No APK build or device test is claimed from this archive audit.
