# SafeGram message filtering — implementation status

Status: first source implementation prepared on feature/message-filter-engine. Compilation is running in GitHub Actions; physical-device verification has not been performed.

## Implemented in this source pass

- Parses comma-, whitespace-, and newline-separated rules, with parentheses for phrases.
- Case-insensitive substring matching and optional whole-word matching.
- Basic Russian Cyrillic-to-Latin transliteration matching.
- Per-account chat exclusions saved locally.
- Exclusion options for user chats, bots, groups, and broadcast channels.
- Optional blocked-sender matching using Telegram's locally loaded blocked-peer list.
- Optional matching of visible text-URL entities.
- Only incoming messages are filtered; your own messages and Saved Messages are never hidden.
- Adds local spoiler entities over matching text. Whole-message spoiler mode and automatic-collapse mode cover the complete message text.
- Applies the same spoiler treatment to message captions and Telegram text entities.
- Does not alter outgoing requests, read receipts, typing state, online/last-seen state, or server data. Message contents are not uploaded or persisted by this feature.

## Explicitly not complete in this pass

- The transparent/low-emphasis rendering option still needs a ChatMessageCell drawing integration.
- A true compact/collapsed message-row presentation is not implemented; automatic-collapse currently uses a full-text spoiler.
- The settings option for excluding individual chats is stored locally, but the settings screen, account switching and peer-ID handling need runtime testing.
- Transliteration currently covers Russian letters and common Latin transliterations, not every language or alternate transliteration scheme.
- Link matching currently handles Telegram text-URL entities; hidden URL forms and other entity types need separate tests.
- The feature's isFiltered helper is implemented for callers, but the current pass primarily applies spoiler entities during text/caption rendering. It does not remove matching messages from the chat timeline.

## Exclusions

Secret-chat messages, service messages, and sponsored messages are not processed. Expiring or self-destructing content is not captured or stored by the filter.

## Verification required

1. GitHub Actions must apply the source integration and complete the Android debug APK build.
2. Runtime checks must cover private chats, groups, channels, captions, text links, emoji/Unicode, Cyrillic/Latin transliteration, exact-word boundaries, exclusions, blocked senders, app restart, and multiple accounts.
3. Confirm normal sending, receiving, notifications, media, and chat scrolling are unaffected.
4. Only after these checks may the feature be labelled as available in an APK.
