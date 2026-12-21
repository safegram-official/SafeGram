# SafeGram Edit History

**Status: implementation patch prepared in SafeGram (`patches/0004-edited-message-history.patch.gz`); Android build and device verification are still pending.**  
Target: SafeGram Beta 2.0. This document defines the expected behavior and implementation checks. A code patch must be validated against the pinned Cherrygram source before it is treated as implemented.



## Current implementation scope (patch 0004)

The current patch adds a global switch to the existing message-customization settings, a pencil-plus-caret edited marker, and a history dialog showing chronological **Было → Стало** text versions. It captures the previous message text on the local storage queue before the edited message replaces the stored row. Only text is retained; media files and serialized media objects are not copied. Replayed updates with unchanged text are ignored. Secret Chats and messages with TTL are excluded. The local table keeps up to 20 revisions per message and prunes entries older than 90 days.

The following items in the full requirements below are **not yet implemented** in this first patch: per-chat On/Off override, selectable 7/30/90-day retention, a dedicated clear-history setting, at-rest encryption specifically for this new history table, preservation of formatting/entities, inline expansion inside the bubble, and character-level added/removed diff highlighting. The current UI opens a history dialog. If the device did not have the previous version when the edit arrived, the history dialog explains that no earlier snapshot was saved. No earlier version can be reconstructed retroactively.

The history is local to the account's existing message database; this patch does not add a SafeGram server upload. The underlying Cherrygram message database is not separately encrypted by this patch, so do not describe the new table as independently encrypted.

## User experience

1. An edited message gets a small pencil indicator by its edited status.
2. When SafeGram has a locally captured previous revision, an adjacent disclosure arrow is shown. Tapping it expands a compact block directly under the message (or opens the same history panel on layouts where inline expansion is not practical).
3. The expanded view shows:
   - **Было** — the original text captured by this device;
   - **Стало** — the current text;
   - a readable diff that highlights removed and added text.
4. Repeated edits form a chronological revision list. The user can compare the original version with the current one and inspect intermediate versions.
5. The arrow must not promise a history that the device never captured. When the server reports an edited message but SafeGram has no earlier local snapshot, keep the ordinary edited indication and do not show a misleading history control. A short explanation may state that the previous version was not captured.
6. The history is read-only. It must not silently resend, restore, or modify any Telegram message.

## Settings and customization

- Add a global switch under **Settings → Chat Customization → Edited Message History**.
- The feature is enabled by default for ordinary chats. The user can turn off SafeGram's capture and history UI.
- Add a per-chat override with three values: **Use global setting**, **On**, and **Off**.
- Turning the feature off stops new captures and hides the SafeGram history indicator/panel. It does not silently erase previously stored records; provide a separate **Clear edit history** action with a confirmation.
- Provide retention choices of **7, 30, or 90 days**, plus a visible storage limit and a manual clear action.
- Do not remove any native Telegram edited status when the SafeGram history feature is disabled.

## Capture and storage requirements

- Capture the old message state before the client replaces it with an edited server update; then store the new state as the next revision.
- Handle both ordinary private/group messages and channel/supergroup messages, including consecutive edits and updates received while the chat is open or loaded from storage.
- Key records by account, dialog/peer, message ID, and revision/edit timestamp so accounts and chats cannot leak into each other's history.
- Deduplicate repeated delivery of the same update. Do not create a revision when the effective text has not changed.
- Persist text and captions needed for comparison, with the original formatting/entities where practical. Do not archive media files; at most retain safe descriptive metadata needed to explain that an attachment changed.
- Keep the data on the device. Do not upload message text or revision history to SafeGram servers, analytics, crash reports, or third-party services.
- Encrypt retained history at rest using the app's approved local key-protection mechanism. Enforce retention and storage limits without blocking message delivery or the UI thread.
- If SafeGram was offline, installed after the edit, or did not receive the old version, it cannot reconstruct that prior text. Do not infer or fabricate missing revisions.

## Exclusions and privacy

- Never capture Secret Chat content.
- Never capture one-time, TTL, disappearing, or self-destructing messages or media.
- Do not use this feature to defeat Telegram's expiration behavior or to retrieve history that Telegram no longer provides.
- Keep edit history separate from deleted-message history, even if a future shared storage helper is used.
- Do not change read receipts, typing indicators, online status, or any other Telegram server-side behavior.

## Acceptance checks

- A normal incoming message edited once shows the pencil and, when the old text was observed, the expandable arrow.
- Expansion presents the exact captured **Было** and current **Стало** text, with additions/removals highlighted.
- Two or more edits are shown in the correct chronological order without duplicate revisions.
- Channel/supergroup edits and messages received while the app was in the background are handled.
- After app restart, captured history remains available until its retention period expires.
- Global and per-chat settings behave independently and survive restart.
- Disabling the feature stops new capture and hides SafeGram history UI; manual clearing removes stored records.
- Expired records and records removed by the storage cap are no longer displayed.
- Messages first seen after an edit do not get a fabricated previous version or a false history arrow.
- Secret Chats and ephemeral/self-destructing content are excluded in all tested paths.
- Tests cover Unicode, emoji, RTL text, line breaks, formatting entities, captions, empty text, and rapid consecutive edits.
- No network request is made to transmit stored message content or edit history.
- Build, install, and in-device tests pass before the feature is announced as available.
