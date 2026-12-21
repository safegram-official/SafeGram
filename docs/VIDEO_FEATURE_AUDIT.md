# Video reference audit — SafeGram

Source: owner-uploaded screen recording (approximately 9 minutes 40 seconds). The recording shows a Cherrygram 11.7.0.1-style Android client and its settings. It is treated as a requirements reference, not proof that the same functions work in the pinned SafeGram source.

## Requirements captured from the recording

### Navigation and chat list
- Bottom navigation destinations: Chats, Contacts, Settings, Calls, and Profile.
- A customizable bottom-tab organizer and quick access to chat folders/organizers such as Favorites and custom folders.
- Account switching and adding accounts; preserve the account page, archive, and Saved Messages.
- Keep the regular chat-row features and chat-level actions: notifications, voice/video calls, in-chat search, wallpaper, clear history, delete chat, and scroll-to-top.
- Settings should retain distinct Basic, Appearance, Chats, Camera, Experimental/WIP, Privacy, and About sections.

### Message filtering
- Enable/disable the filter and enter words or phrases. The on-screen instructions show comma, space, and newline separators, with parentheses for multi-word phrases.
- Optional transliteration detection and exact whole-word matching.
- Exclude selected chats and optionally exclude users, bots, groups, or channels.
- Filter messages from blocked senders and match keywords in URL entities/links.
- Hide the entire matching message under a spoiler, automatically collapse it, and optionally make it visually less prominent/transparent.

### iOS-style message menu
- Optional blurred/dimmed chat background.
- Selected message lifted and centered, with reaction choices above it.
- Configurable actions such as Reply, Copy, Pin, Save, and Delete.
- Choose tap or long-press to open the menu; support keeping the finger down to move to an action.
- Optional Android system blur, show the complete media album, remember keyboard state, and compact/customizable menu items.
- The recording says the original iOS-style menu is not supported on tablets; SafeGram should have a tablet-safe fallback instead of losing actions.

### Account and profile screens
- Preserve account switching/add-account, account information, archive, Saved Messages, profile edit, username/about, birthday/business-hours fields where Telegram supports them, and profile publications/archive.
- These are primarily Telegram account/profile surfaces, not new SafeGram server features. Keep the upstream behavior and avoid inventing SafeGram-only balances or data.

### About and project identity
- Use a SafeGram-owned version/about page, SafeGram-owned update mechanism, news channel, and source-code destination. Do not leave Cherrygram update/community links in the SafeGram build.
- The supplied project links are documented separately in the main product specification.

## Audit against pinned Cherrygram source

The exact pinned source archive was inspected after the owner uploaded it.

| Area | Source finding | SafeGram status |
|---|---|---|
| Bottom-tab organizer | Settings entry exists, but `MainTabsPreviewCell` layout, tab population, and edit-mode methods are empty. | Not working; implement editor and persistence. |
| Message filter | Settings screen/configuration exists; `MessagesFilterHelper` methods are stubs (no matching, spoiler generation, block decision, or exclusions persistence). | Not working; implement filter engine. |
| iOS message menu | Settings screen exists; `MessageMenuHelper` UI/action methods are empty and `allowNewMessageMenu()` always returns false. | Not working; implement interaction and fallback. |
| Chat actions and account/profile surfaces | Mostly inherited from Telegram/Cherrygram. | Preserve and regression-test; do not label them SafeGram-exclusive. |
| About/update identity | Pinned source includes Cherrygram identity and its own update/community entries. | Replace with SafeGram-only identity and owner-controlled updates. |

## Integration decisions

1. Keep the SafeGram ghost quick switch in the top app bar, to the left of search. It is local screen protection only.
2. Keep the three-line SafeGram menu as the home for feature/settings shortcuts, including Message Filter and iOS Message Menu.
3. Preserve the existing bottom navigation and folders while implementing a real tab editor.
4. Implement Message Filter and iOS Message Menu rather than merely exposing their existing placeholder settings pages.
5. Do not inherit Cherrygram's payment/donation unlock service or external update prompts as SafeGram infrastructure. Any SafeGram access policy must be owner-controlled.
6. Do not claim any of these video-referenced features are working in an APK until a full build and device checks pass.

## Acceptance checks

- Reordering and hiding bottom tabs persists after app restart; folders remain usable.
- Each filter option changes actual message rendering, and hidden text can be revealed without losing the message.
- iOS-style menu actions obey Telegram permissions; background blur, tap/long-press, media albums, and keyboard state all work on supported devices.
- Tablet and lower-API fallbacks keep message actions accessible.
- Chat context actions, multiple accounts, archive, Saved Messages, and profile pages survive SafeGram branding changes.
- SafeGram About exposes only SafeGram-owned update/news/source destinations.
- Test message send/receive, notifications, media, calls, folders, and background operation after each integration.


## Additional visual review of the full 9:40 recording

The screen sequence confirms the exact hierarchy required for SafeGram:

- The profile screen shows a profile header, account-switch/add-account card, account details, Archive, Saved Messages, a dedicated Cherrygram settings row, and the five-item bottom bar. SafeGram replaces the Cherrygram settings row; the account/archive/Saved Messages functions and five bottom tabs remain.
- The category menu is a compact screen titled "Настройки …" with the seven top-level categories **Основные**, **Внешний вид**, **Чаты**, **Камера**, **Экспериментальные // W.I.P.**, **Конфиденциальность**, and **О приложении**. Recreate this exact category hierarchy under the SafeGram name.
- The category screen has a black background, dark rounded content cards, colored square icons, white category titles and grey one- or two-line descriptions. Do not turn it into a large promotional dashboard.
- The recording shows detailed subpages for Appearance, Chats, Privacy and Basic options, plus an About screen and updater page. SafeGram equivalents should be grouped under the corresponding SafeGram category, with any remaining essential app controls retained but no Cherrygram-branded menu or support sections.
- The original support panel contains Cherrygram donation/PRO and alternative-support prompts. These must be removed from SafeGram UI and not replaced by third-party ads.
- The recording includes updater and About surfaces; SafeGram must show its own app version, SafeGram release notes and owner-controlled update origin, while preserving required legal attribution.

The frame review is based on the visible UI. It is not a claim that every screen or behavior in the source ZIP has been compiled or runtime-tested.
