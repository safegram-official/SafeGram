#!/usr/bin/env python3
"""SafeGram fixes applied after rebranding: no donations/promo, history bugs, links.

Every edit requires the exact expected number of matches and fails otherwise.
"""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: safegram_fixes.py <upstream-checkout>")
JAVA = Path(sys.argv[1]).resolve() / "TMessagesProj/src/main/java"
CLIENT = "com/safegram/client/"


def sub(rel: str, pattern: str, new: str, count: int = 1) -> None:
    path = JAVA / rel
    text, found = re.subn(pattern, lambda _: new, path.read_text(encoding="utf-8"), flags=re.S)
    if found != count:
        raise SystemExit(f"{rel}: expected {count} match(es), found {found}: {pattern[:90]!r}")
    path.write_text(text, encoding="utf-8")


def literal(rel: str, old: str, new: str, count: int = 1) -> None:
    sub(rel, re.escape(old), new, count)


# --- Donations and third-party promo ---
config = CLIENT + "donates/SafeGramDonatesConfig.kt"
sub(config, r"private val REMOTE_URLS = listOf\(.*?\n    \)",
    "private val REMOTE_URLS = emptyList<String>()")
sub(config, r"private val defaults = mapOf\(.*?\n    \)",
    "private val defaults = emptyMap<String, Entry>()")

navigator = CLIENT + "preferences/SafeGramPreferencesNavigator.kt"
literal(navigator, "DonatesPreferencesEntry().forceShowDonates(force).also(fragment::presentFragment)",
        "fragment // SafeGram takes no donations")
literal(navigator, "AlternativeSupportScreen().also(fragment::presentFragment)",
        "fragment // no third-party promo")

# Settings: drop the whole "Support" section (donations and promo services).
settings = CLIENT + "preferences/CGPreferencesEntry.java"
sub(settings,
    r"        items\.add\(UItem\.asHeader\(getString\(R\.string\.DP_Support\)\)\);.*?"
    r"(?=        if \(SafeGramFirebaseConfig\.INSTANCE\.getShowProxyInSettings\(\))",
    "")

about = CLIENT + "preferences/AboutPreferencesEntry.java"
sub(about, r"if \(getConnectionsManager\(\)\.isTestBackend\(\)\) \{\s*donateView\.setVisibility\(View\.GONE\);\s*\}",
    "donateView.setVisibility(View.GONE);")

# --- Links ---
literal(about, "https://gitlab.com/safegram1/SafeGram-project",
        "https://github.com/safegram-official/SafeGram", 2)
literal(CLIENT + "preferences/DonatesPreferencesEntry.java",
        "https://t.me/SafeGramSupport", "https://t.me/scam_beta")

# --- Deleted-message history ---
storage = "org/telegram/messenger/MessagesStorage.java"
# Without a dialog id, message ids are only unique outside channels.
literal(storage, '(dialogId == 0 ? "1" : "uid = " + dialogId)',
        '(dialogId == 0 ? "is_channel = 0" : "uid = " + dialogId)')
literal(storage, 'database.executeFast("DELETE FROM edited_message_history").stepThis().dispose();',
        'database.executeFast("DELETE FROM edited_message_history").stepThis().dispose();\n'
        '                database.executeFast("DELETE FROM safegram_deleted_messages").stepThis().dispose();')
# The user's own deletions must not be kept.
sub("org/telegram/messenger/MessagesController.java",
    r"[ \t]*if \(!scheduled && !quickReplies && !welcomeMessages\) \{\s*"
    r"getMessagesStorage\(\)\.preserveDeletedMessagesForSafeGram\(dialogId, messages\);\s*\}\n",
    "")

print("SafeGram fixes applied: donations and promo removed, history and links fixed.")
