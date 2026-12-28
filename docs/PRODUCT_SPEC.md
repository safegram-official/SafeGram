# SafeGram — product specification

Status: working product requirements, compiled from the owner's messages and prior reference videos. The owner's 2026-12-28 full-screen recording is documented in [VIDEO_REFERENCE_AUDIT_RU.md](VIDEO_REFERENCE_AUDIT_RU.md) and supplements this specification with additional settings, visual checkpoints and implementation priorities.
This is a plan. Items below are not claims of implemented or tested functionality. When a screen in the recording belongs to Cherrygram, Telegram or Nekogram, treat it as a reference only; port selectively after source, license, privacy and runtime review.

## Product direction

SafeGram is one Android Telegram client built on a single primary upstream tree, not a merge of multiple complete apps. Cherrygram is the selected primary base candidate. Features from AyuGram, NovaGram, OctoGram and the specifically identified TeleGyou source may be ported selectively after source, version, license, privacy, and regression review.

The uploaded SafeGram image is the current visual reference: dark background, purple/violet primary accent, white typography, crown/shield privacy identity, and a compact recognizable messenger layout. The three uploaded videos are concept presentations, not proof that any depicted feature already exists or works. Use them as requirements and visual references only.

Performance, account reliability, and basic Telegram behavior outrank feature count. Do not merge unrelated implementations just to claim feature parity.

## SafeGram Settings — exact screen hierarchy from owner's video

The owner's 9 minute 40 second screen recording is the controlling UI reference. Keep the same native-style Android navigation and information density: dark/black background, rounded charcoal cards, colored category icons, strong white headings, muted grey descriptions. Do not redesign this as a dashboard, store, or marketing page.

### Profile screen

- Keep the regular profile/account layout shown in the recording: profile picture and account identity; account switcher and Add Account; Account details; Archive; Saved Messages; bottom navigation with Chats, Contacts, Settings, Calls, Profile.
- Replace the row **Настройки Cherrygram** with a single prominent row **Настройки SafeGram**.
- Remove Cherrygram support/donation/alternative-support cards, Cherrygram PRO prompts, Cherrygram promotional links, and third-party update destinations.
- Remove visible stock-branded settings entry points such as "Настройки Telegram/Cherrygram". The actual underlying messenger capabilities must remain accessible through SafeGram-owned settings so core chat, notification, storage, privacy, camera and account behavior is not broken.
- Show a small SafeGram-owned checkmark/badge beside developer identity `@scam_beta` labelled "Разработчик SafeGram".
- Show a SafeGram-owned checkmark/badge beside the official channel `@safegram_news` labelled "Официальный канал SafeGram".
- These are in-app SafeGram identity marks only. They are not Telegram platform verification and must not impersonate Telegram's official verified badge.

### SafeGram Settings category screen

The screen should follow the same list style and simple category hierarchy from the recording. Use these categories, with SafeGram-specific labels and no Cherrygram identity:

1. **Основные** — SafeGram general preferences, language, startup behavior, account-level options and app defaults.
2. **Внешний вид** — themes, app appearance, chat appearance, message styling, animations, snowfall settings (density, speed, wind, size, opacity).
3. **Чаты** — chat list, folders, message behavior, edited/deleted message history controls, message filter, iOS-style message menu, chat customization.
4. **Камера** — camera and photo/video capture preferences. Preserve actual upstream camera functionality.
5. **Экспериментальные // W.I.P.** — unfinished SafeGram features, clearly labelled W.I.P.; never show a non-working setting as active/available.
6. **Конфиденциальность** — app lock, local screen privacy, device/session privacy where supported and data-protection settings. Put the dedicated Ghost Mode entry at the top of this section, and also expose a direct **Режим призрака** category in the SafeGram settings list.
7. **О SafeGram** — SafeGram version/build, Beta 2.0 information, owner-controlled update checker, signature/checksum status, source repository, official channel, developer contact and mandatory legal attribution.

### Dedicated Ghost Mode screen

- A separate category with a ghost icon and title **Режим призрака**, not just a menu switch.
- Master On/Off switch; app password/PIN set/change/confirm flow; optional biometric unlock; auto-lock delay; hide app previews in Recents; screenshot protection; per-chat local preview/visibility controls where supported.
- The one-tap ghost icon remains in the chat-list top app bar immediately to the left of Search; tap toggles local screen protection and long press opens the dedicated Ghost Mode screen.
- Be truthful: local FLAG_SECURE/app-lock controls do not hide server-side online/last-seen status, suppress read receipts, or falsify typing. Do not alter Telegram protocol state to simulate stealth presence.

### All other SafeGram feature screens

- **История удалённых сообщений** — local history, trash icon or "Сообщение удалено" label, configurable transparency, retention and clear controls; exclude Secret Chats and TTL/self-destructing content.
- **История изменённых сообщений** — pencil marker beside edited messages, adjacent expand arrow, chronological "Было → Стало" view and revision history.
- **Фильтр сообщений** — word/phrase rules, transliteration, whole-word option, exclusions for chats/users/bots/groups/channels, link/entity matches, blocked senders, hide-as-spoiler/auto-collapse/low-emphasis; always reversible and local.
- **iOS-стиль меню сообщений** — free in SafeGram, background dim/blur, selected-message card, reactions, Reply/Copy/Pin/Save/Delete actions subject to Telegram permissions, tap/long-press setting, album preview, keyboard state, compact/custom action layout and tablet/Android fallback.
- **Органайзер нижних вкладок** — reorder/show/hide eligible tabs, save after restart, preserve Chats/Contacts/Settings/Calls/Profile defaults and folders.
- **Медиа и голос** — Media Hub, Voice Intelligence and voice tools.
- **Дополнительные инструменты** — Multi Account Pro, Saved Messages 2.0, Ultra Search, Smart Scheduler, Quick Replies, Chat Analytics Pro, Smart Notifications.
- **Обновления SafeGram** — only SafeGram owner-controlled update source, signed release metadata, APK signature/checksum validation, no Cherrygram updater popups.

### Placement and status rules

- All SafeGram-only options must live under **Настройки SafeGram**, not scattered across stock Telegram/Cherrygram settings menus.
- Keep the existing five bottom navigation tabs.
- Keep the Ghost Mode top-bar quick button as a separate shortcut in addition to the full settings page.
- Status labels must truthfully distinguish "Есть в исходниках", "В разработке", "Планируется", and "Проверено в APK".
- SafeGram-authored local UI functions (including iOS-style menu and message filter) are intended to be free without Cherrygram donor/marketplace locks. Telegram's server-side Premium restrictions are unchanged.
- Mandatory Cherrygram/Telegram copyright and license attribution remain in About/legal information, while all Cherrygram marketing, donation and support elements are removed from the user-facing UI.

## Navigation and settings

### Chat list

- Keep the SafeGram ghost control in the top app bar as the first action icon, to the left of the search/action icons—not inside the search field.
- Replace the overflow control at the opposite end of the app bar with a three-horizontal-line SafeGram menu button.
- The ghost control has a clear active/inactive appearance and toggles local screen protection with one tap. Long press opens the detailed Privacy settings.
- The three-line menu groups SafeGram controls and shortcuts first: local screen protection, edited-message-history switch, bottom-tab customization, appearance/snowfall, chat/message customization, and privacy settings. The menu contains only SafeGram-specific shortcuts; do not retain Cherrygram promotional or settings menu items.
- The ghost control protects the local app window only; it does not falsify Telegram read receipts, online status, typing status, or other server-visible state.
- Keep the chat list clean; do not add a large banner.

### Bottom navigation and organizers

- Preserve the standard chats, contacts, calls, and settings destinations.
- Keep chat folders/organizers; they must not disappear during UI redesign.
- Add customizable tabs: the SafeGram audit patch now provides a preview editor where tapping a tab toggles visibility and horizontal dragging changes order; the selected order is saved to CherrygramAppearanceConfig. The build and device behavior remain pending verification.
- The owner-provided video shows the Chats, Contacts, Settings, Calls, and Profile bottom destinations, plus quick folder/organizer access. Preserve these destinations and the existing folder behavior.
- Do not consider the tab organizer complete until the preview supports actual drag-reordering and visibility changes and persists the resulting order. In the pinned source, `MainTabsPreviewCell` currently has empty `onMeasure`, `onLayout`, `setTabs`, and edit-mode/listener methods; the visible settings entry alone is not a working editor.
- Support smart/custom folders and chat-list filter chips.
- Ensure layouts work on both phone and tablet.

### Settings

- Preserve the existing main settings and Appearance section.
- Keep the section name "Privacy" unchanged.
- Put local privacy controls under Privacy.
- The three-line SafeGram menu should expose shortcuts for bottom-tab customization, appearance/snowfall, chat customization, privacy, message filtering, and the iOS-style message menu. These are navigation shortcuts only; do not present incomplete screens as completed functions.
- Add distinct destinations for VPN, chat lock/security, SafeGram AI, Media Hub, Voice Intelligence, automation/auto-reply, statistics, and account management. Avoid duplicating a setting in multiple places.
- Keep existing Cherrygram settings that are useful and stable; do not remove organizers or useful core navigation.

### Supplemental video reference

The 2026-12-28 owner recording is an additional requirements source. See
[VIDEO_REFERENCE_AUDIT_RU.md](VIDEO_REFERENCE_AUDIT_RU.md) for time-coded UI observations,
red-annotation checkpoints, and safety/license exclusions. It includes screens from
SafeGram Beta 2.0, Cherrygram and other clients; only SafeGram-specific requirements
are direct implementation targets. Third-party-client screens are port candidates,
not a mandate to merge whole apps or reproduce their branding/backend.

### About

- Use the owner-approved purple artwork as the default SafeGram launcher icon. The supplied blue and graphite artworks are alternate icon variants. The Appearance screen must provide an icon picker with preview and Apply action; the selected variant must persist and be reflected in launcher/round icon and Splash Screen after relaunch. The build pipeline must validate the complete image bytes before creating Android resources.
- Replace the TikTok destination only after the owner supplies the exact account URL.
- Remove in-app source-code, translation-contribution, and website buttons as requested, but retain required license/copyright notices and make the corresponding source available when distributing GPL-derived binaries.
- Keep the Privacy Policy and support/contact entry.
- Keep other useful About entries unless they conflict with the final branding/legal review.
- Clearly disclose that SafeGram is an unofficial third-party Telegram client using the Telegram API.
- Do not use the official Telegram logo as the SafeGram app logo; the supplied paper-plane mark needs a brand/trademark review and likely a distinct SafeGram symbol.

## Privacy and security

### Local privacy quick mode

- The ghost-shaped button on the chat list activates local screen privacy: hide/blur app previews in Recents, conceal message content in supported notifications, optionally lock the app, and apply a configured privacy overlay.
- Allow a configurable auto-lock timer and an emergency screen-hide action.
- Do not falsify Telegram read receipts, typing indicators, online/last-seen state, or upload state. Telegram API Terms expressly prohibit a "ghost mode" that tampers with these states. Keep this limitation visible in documentation and UI copy.
- Do not claim that SafeGram can reveal every user's hidden online status or unlock Premium-only server information.

### Chat and device protection

- Per-chat PIN/biometric lock.
- Local protected/hidden chat folder and a second app profile/decoy view, with clear explanation that this only changes the local UI and does not create a hidden Telegram account on Telegram servers.
- Optional emergency shake after explicit opt-in and sensitivity calibration. The immediate action should hide the current screen or lock SafeGram, not delete data.
- Optional duress PIN may wipe locally encrypted SafeGram data only after explicit setup and a clear irreversible-loss warning. A local wipe cannot erase Telegram cloud messages, revoke remote copies, or factory-reset Android. Do not describe it as a Telegram account reset.
- Protect PIN-derived keys with Android Keystore-backed encryption; rate-limit PIN attempts and make recovery limits clear.

### Links, spam, and message history

- Link safety: normalize and show the destination domain before opening; warn on known malicious or deceptive patterns. Do not promise perfect fraud detection.
- Message Filter: a user-configurable word/phrase filter for incoming messages. Accept comma-, space-, and newline-separated terms; parentheses group multi-word phrases. Support optional transliteration matching, exact whole-word matching, per-chat exclusions, user/bot/group/channel exclusions, filtering from blocked senders, URL/entity keyword checks, whole-message spoiler hiding, automatic collapse, and a transparent/low-emphasis style.
- Filtering must be local, deterministic, and reversible. Do not delete, alter, or send messages; users must be able to reveal any hidden text manually. Link matching must not open or fetch the URL.
- In the pinned Cherrygram source, the settings screen exists, but `MessagesFilterHelper` currently returns `false`/original text and its exclusion-list persistence is a no-op. Implement and test the engine before claiming filtering works.
- Anti-spam: configurable filters, mute/block, and an explicit report flow. Never silently upload chat text or attachments to SafeGram support.
- SafeGram Edit History is a planned local feature for ordinary messages: preserve observed text revisions, show an edited marker with an expandable before/after history, and provide global and per-chat controls. Follow the privacy, retention, and acceptance requirements in [EDITED_MESSAGE_HISTORY.md](EDITED_MESSAGE_HISTORY.md). Never preserve Secret Chat content, self-destructing media, or one-time content.
- Do not save or retain one-time/self-destructing media. Telegram API Terms require self-destructing content to disappear.
- Phone-number privacy should use supported Telegram privacy settings; masking the number in SafeGram's local UI does not change server-side visibility.

## AI and provider keys

- Candidate provider adapters: Google Gemini, OpenAI API, and OpenRouter. Add more only after API, pricing, and security review.
- Users may bring their own API keys. Store keys using Android Keystore-backed encryption; never commit them to Git or send them to SafeGram analytics.
- Explain that ChatGPT consumer subscriptions are not OpenAI API credits and do not supply an API key.
- Potential standalone AI tools: user-entered prompts, drafting, translation of user-entered text, local/help content, and optional transcription of files the user explicitly selects, subject to provider and Telegram policy review.
- Telegram API Terms currently prohibit using, accessing, or aggregating Telegram-derived data to train, fine-tune, or otherwise develop/enhance/deploy AI/ML models. Therefore automatic AI analysis, summarization, transcription, or reply generation based on Telegram chat content is on hold pending legal/API permission. Do not silently upload messages, chats, voice notes, or media to a third-party model.
- Show provider, model, cost/usage where available, and exact data handling before every permitted external request.


### Message context menu

- Provide an optional iOS-inspired message menu: blur/dim the chat behind it, lift and center the selected message, and show reactions above the message.
- Keep essential actions configurable, including Reply, Copy, Pin, Save, and Delete. Preserve Telegram permission rules and the native options when the user disables the style.
- Offer settings for background blur, Android system/native blur where supported, opening by tap versus long press, showing a complete media album, remembering keyboard visibility, and compact/customizable action layout.
- On tablets or unsupported Android versions, use a stable native fallback rather than hiding message actions.
- The pinned Cherrygram source contains the settings screen, but `MessageMenuHelper.createMenu`, `hideMessageView`, `drawCopyInChat`, and `runAfterMenuClosed` are empty and `allowNewMessageMenu()` returns false. Therefore the iOS-style interaction is not active in that source and requires implementation and regression testing.

## Media, voice, and convenience

- Media Hub: unified media/file browser, download history, saved items, and storage controls.
- Download Manager: queue, priorities, concurrent tasks where supported, pause/resume, retry after interruption, background progress notifications, and automatic download rules.
- A "Turbo" label may describe queue/concurrency optimization only. Do not promise bypass of Telegram server-side Premium restrictions, CDN limits, rate limits, or server throttling.
- Voice Intelligence: optional speech-to-text, translation, playback speed, and configurable enhancement/noise reduction where supported and legally permitted. Do not bypass Telegram's Premium/server restrictions; own-key provider/local processing options must be separately reviewed.
- Long voice-note summary and AI context features are on hold for Telegram-originated audio until the Telegram API terms issue is resolved.
- Improve round-video recording with camera quality, resolution, frame-rate, autofocus, stabilization/OIS/EIS and noise-reduction controls where the device and CameraX support them.
- Auto-reply: separate settings page with schedules, accounts/chats, message templates, exclusions, and dry-run preview.
- Quick replies and scheduled messages.
- Chat statistics: local usage metrics such as time spent and downloaded media; transparent collection, local by default, with reset/export controls.
- Multi Account Pro: account switching and per-account settings.
- Saved Messages 2.0, Ultra Search, Smart Notifications, Smart Scheduler.

## SafeGram feature access model

- SafeGram-authored, device-side interface features are free to every SafeGram user. Do not require Cherrygram donations, marketplace status, a Cherrygram remote license endpoint, or third-party entitlement flags.
- This includes the SafeGram iOS-inspired message context menu and its local options (blur/background, press gesture, album preview, keyboard state, compact layout), the local message filter, and the bottom-tab organizer.
- Implement these as SafeGram-owned code and settings; do not falsify a purchase, donation, Telegram Premium subscription, or another provider's entitlement.
- Telegram server-side Premium capabilities and other server-enforced limits remain subject to Telegram's actual account entitlement. SafeGram must not bypass or spoof those server checks.
- Do not reuse Cherrygram's feature-usage telemetry or donor verification when implementing SafeGram-free client features. Keep SafeGram analytics disabled by default and do not send Telegram user IDs, usernames, or message content to third parties without a separate, explicit, documented choice.

## Appearance and profile

- Purple/violet is the primary SafeGram accent; preserve the supplied dark/purple direction. The owner-approved purple icon is the default. Also provide blue and graphite icon variants in the Appearance icon picker, plus a "Splash in icon colour" preference. Never layer a second plane on top of the complete supplied icon.
- Keep useful source Appearance options; add an iOS-inspired style as an optional theme, not a forced redesign.
- Add message font choices, avatar frames, animated profile cover, emoji status, display-name color, and optional profile decoration.
- Locally rendered avatar frames/status decorations are visible only to SafeGram users unless an explicit compatible shared format is designed.
- Keep animations, blur, and glow effects optional to protect performance and battery life.

## Advertising and compliance

- Do not add advertising SDKs, ad banners, or third-party promotional placements to SafeGram.
- Remove third-party promotional placements from SafeGram settings and SafeGram-owned screens.
- Telegram's official sponsored messages in channels must remain supported under the current Telegram API Terms. Do not remove or suppress official Telegram sponsored messages.
- A bot's message is not automatically an advertisement; use conservative classification and user controls.
- Preserve the legally required Telegram API disclosure, own API ID, trademark, and source-license obligations.

## VPN

- A VPN settings page may support user-provided profiles/subscriptions and a tested open-source tunnel core after license review.
- A codebase or VPN client does not provide free VPN servers. A genuinely free SafeGram-operated service requires infrastructure, bandwidth funding, abuse controls, privacy policy, and ongoing operations.
- Do not select or import a VPN implementation until the exact TeleGyou repository/source URL is identified and its license, server model, security design, and dependencies are reviewed.
- Do not combine incompatible GPL versions without a legal compatibility review.

## Delivery order

1. Obtain the exact source tree for the selected Cherrygram release, including submodules; pin its commit and dependency versions.
2. Build an unmodified upstream debug APK and verify a reproducible build.
3. Audit license notices, API keys, analytics, crash reporting, network endpoints, and binary/source correspondence.
4. Replace the temporary starter with the upstream Android project in a separate baseline branch; keep a rollback point.
5. Implement SafeGram branding and navigation, preserving organizers and settings.
6. Implement local privacy quick mode and chat lock; do not implement forbidden ghost-presence behavior.
7. Port selected stable features from AyuGram, NovaGram, and OctoGram one at a time, with tests.
8. Add AI only within the policy boundary described above.
9. Add VPN only after exact source, licensing, and server infrastructure are established.
10. Produce APKs only after actual CI/build/install tests pass.

## Acceptance rules

- Every change has a defined scope, tests, and a separate commit.
- A visible settings switch is not proof of a working feature.
- Test login, account switching, chat list, message send/receive, search, folders, media, notifications, calls, and background behavior after any upstream or core change.
- Test on phone and tablet and measure startup, memory, scroll smoothness, battery, and download behavior.
- Do not claim an APK is built or tested unless an actual build and install/run test succeeded.
