#!/usr/bin/env python3
"""Adjust the pinned Cherrygram snapshot and run SafeGram's own scripts.

Cherrygram 11.8.0 ships the optional UI classes that older snapshots lacked, so
the former fallback stubs are gone. Every source edit is guarded by exact-match
checks so upstream drift fails early instead of silently rewriting unrelated code.
"""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: fix_upstream_compat.py <upstream-checkout>")

root = Path(sys.argv[1]).resolve()

def file(rel: str) -> Path:
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Required source file is missing: {rel}")
    return p

def replace_once(rel: str, old: str, new: str) -> None:
    p = file(rel)
    data = p.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"{rel}: expected one exact match, found {count}: {old[:100]!r}")
    p.write_text(data.replace(old, new, 1), encoding="utf-8")

def insert_before_last_brace(rel: str, addition: str) -> None:
    p = file(rel)
    data = p.read_text(encoding="utf-8")
    pos = data.rfind("}")
    if pos < 0:
        raise SystemExit(f"{rel}: closing brace not found")
    p.write_text(data[:pos] + addition + data[pos:], encoding="utf-8")

# The public message-menu helper is still a set of empty placeholders. SafeGram's
# own scripts replace them later, so bring the two they anchor on to one shape.
menu_helper = "TMessagesProj/src/main/java/com/safegram/client/chats/ui/MessageMenuHelper.java"
replace_once(
    menu_helper,
    "    public boolean openMenuByLongPress() {\n        return false;\n    }\n",
    "    public boolean openMenuByLongPress() { return false; }\n"
)
replace_once(
    menu_helper,
    "    public boolean onChatListTouchEvent(MotionEvent ev) {\n        return false;\n    }\n\n"
    "    /** Список чата должен один раз получить ACTION_CANCEL: снять нажатие, свайп-ответ, скролл. */\n"
    "    public boolean takeChatListCancel() {\n        return false;\n    }\n",
    "    public boolean onChatListTouchEvent(android.view.MotionEvent event) { return false; }\n"
    "    public boolean takeChatListCancel() { return false; }\n"
)

# Cherrygram 11.8.0 split «Messages and profiles» into two screens; SafeGram's menu
# shortcut for chat appearance now opens the message appearance screen.
dialogs = "TMessagesProj/src/main/java/org/telegram/ui/DialogsActivity.java"
replace_once(
    dialogs,
    "import com.safegram.client.preferences.MessagesAndProfilesPreferencesEntry;\n",
    "import com.safegram.client.preferences.MessageBubblesPreferencesEntry;\n"
)
replace_once(
    dialogs,
    "presentFragment(new MessagesAndProfilesPreferencesEntry())",
    "presentFragment(new MessageBubblesPreferencesEntry())"
)

# The snowfall dialog from patch 0002 uses a cell whose import upstream 11.8.0
# no longer has in this file.
replace_once(
    "TMessagesProj/src/main/java/com/safegram/client/preferences/helpers/AlertDialogSwitchers.java",
    "import org.telegram.ui.Cells.HeaderCell;\n",
    "import org.telegram.ui.Cells.HeaderCell;\nimport org.telegram.ui.Cells.TextInfoPrivacyCell;\n"
)

# One APK per processor type plus a universal one.
replace_once(
    "TMessagesProj_App/build.gradle",
    "    splits.abi {\n        enable false\n",
    "    splits.abi {\n        enable true\n"
)

# Cherrygram 11.8.0 added a screen that locks an account out of the app by its ID.
# SafeGram must never block anyone remotely, so the entry point does nothing.
replace_once(
    "TMessagesProj/src/main/java/org/telegram/ui/LaunchActivity.java",
    "    public static void showAccountRestricted(long userId) {\n"
    "        AccountRestrictedView.restrictedUserId = userId;\n"
    "        if (instance != null) {\n"
    "            instance.showAccountRestrictedView(userId);\n"
    "        }\n"
    "    }\n",
    "    public static void showAccountRestricted(long userId) {\n"
    "        // SafeGram: remote account restriction is switched off.\n"
    "    }\n"
)

# SafeGram's edited-history title uses the CharSequence overload of setTitle.
history = "TMessagesProj/src/main/java/org/telegram/messenger/EditedMessageHistoryController.java"
replace_once(
    history,
    ".setTitle(R.string.SG_EditHistoryTitle)",
    ".setTitle(org.telegram.messenger.LocaleController.getString(R.string.SG_EditHistoryTitle))"
)
replace_once(
    history,
    ".setPositiveButton(R.string.OK, null)",
    ".setPositiveButton(org.telegram.messenger.LocaleController.getString(R.string.OK), null)"
)

# Sanity check of the edit above.
history_text = file(history).read_text(encoding="utf-8")
if ".setPositiveButton(R.string.OK, null)" in history_text:
    raise SystemExit("Edited message history still uses the incompatible integer button-title overload")

print("SafeGram upstream compatibility pass applied with exact-match checks.")

# SafeGram's own fixes run last, on the rebranded and compatible tree.
import subprocess

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("safegram_fixes.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_ios_menu.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_deleted_history.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_main_tabs.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_badges.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_ios_style.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_folders_and_dead_switches.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_ghost_mode.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_beta3_list.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_extras.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_circled.py")), str(root)],
    check=True,
)
subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_videos.py")), str(root)],
    check=True,
)
subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_videos2.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_menu_video.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_support.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_icons.py")), str(root)],
    check=True,
)
