#!/usr/bin/env python3
"""Переключатели чатов, дополнения «Призрака», шаблоны сообщений и скрытый раздел."""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
messenger = java / "org/telegram/messenger"
ui = java / "org/telegram/ui"
preferences = java / "com/safegram/client/preferences"

TWEAKS = "org.telegram.messenger.SafeGramTweaks"
CHATS = "org.telegram.messenger.SafeGramHiddenChats"
PREFS = "com.safegram.client.preferences"


def replace(path, old, new, count=1):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"videos2: {path.name}: ожидалось {count} совпадений, найдено {found}: {old[:90]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


for name in ("SafeGramTweaks", "SafeGramTemplates", "SafeGramHiddenChats"):
    shutil.copyfile(overlay / f"{name}.java", messenger / f"{name}.java")
for name in ("SafeGramExtraPreferencesEntry", "SafeGramHiddenChatsPreferencesEntry"):
    shutil.copyfile(overlay / f"{name}.java", preferences / f"{name}.java")

chat = ui / "ChatActivity.java"
# Приветственный стикер. Замок платных сообщений в той же ветке остаётся.
replace(chat,
        "} else if (preloadedGreetingsSticker != null && currentUser != null && !userBlocked || userInfo != null",
        f"}} else if (preloadedGreetingsSticker != null && currentUser != null && !userBlocked && !{TWEAKS}.get({TWEAKS}.NO_GREETING) || userInfo != null")
replace(chat,
        "                if (emptyMessage == null) {\n                    greetingsViewContainer = new ChatGreetingsView(",
        f"                if (emptyMessage == null && {TWEAKS}.get({TWEAKS}.NO_GREETING)) {{\n"
        "                    emptyMessage = LocaleController.getString(R.string.NoMessages);\n"
        "                }\n"
        "                if (emptyMessage == null) {\n                    greetingsViewContainer = new ChatGreetingsView(")
# Запятая после упоминания.
replace(chat, 'replaceWithText(start, len, "@" + username + " ", false);',
        f'replaceWithText(start, len, "@" + username + {TWEAKS}.afterMention(start), false);')
replace(chat, 'replaceWithText(start, len, "@" + UserObject.getPublicUsername(user) + " ", false);',
        f'replaceWithText(start, len, "@" + UserObject.getPublicUsername(user) + {TWEAKS}.afterMention(start), false);')
# Пункты меню чата.
replace(chat,
        "                headerItem.lazilyAddSubItem(search, R.drawable.msg_search, LocaleController.getString(R.string.Search));\n",
        "                headerItem.lazilyAddSubItem(search, R.drawable.msg_search, LocaleController.getString(R.string.Search));\n"
        "                if (chatMode == 0) {\n"
        "                    headerItem.lazilyAddSubItem(SAFEGRAM_TEMPLATES, R.drawable.msg_edit, \"Шаблоны сообщений\");\n"
        "                    if (currentEncryptedChat == null) {\n"
        "                        headerItem.lazilyAddSubItem(SAFEGRAM_HIDE_CHAT, R.drawable.msg_archive, \"Скрытый раздел\");\n"
        "                    }\n"
        "                }\n")
replace(chat, "    private final static int search = 40;\n",
        "    private final static int search = 40;\n"
        "    private final static int SAFEGRAM_TEMPLATES = 9901;\n"
        "    private final static int SAFEGRAM_HIDE_CHAT = 9902;\n")
replace(chat,
        "            public void onItemClick(final int id) {\n"
        "                getChatActivityHelper().checkActionBarOptions(\n",
        "            public void onItemClick(final int id) {\n"
        "                if (id == SAFEGRAM_TEMPLATES) {\n"
        f"                    {PREFS}.SafeGramExtraPreferencesEntry.pick(ChatActivity.this, text -> {{\n"
        "                        if (chatActivityEnterView != null) chatActivityEnterView.setFieldText(text);\n"
        "                    });\n"
        "                    return;\n"
        "                } else if (id == SAFEGRAM_HIDE_CHAT) {\n"
        f"                    {PREFS}.SafeGramHiddenChatsPreferencesEntry.toggle(ChatActivity.this, dialog_id);\n"
        "                    return;\n"
        "                }\n"
        "                getChatActivityHelper().checkActionBarOptions(\n")

bubble = ui / "ActionBar/MessageDrawable.java"
replace(bubble, "isBottomNear = bottomNear;",
        f"isBottomNear = bottomNear || {TWEAKS}.get({TWEAKS}.NO_TAIL);", 2)

send = messenger / "SendMessagesHelper.java"
# Отложка считается один раз при объявлении: лямбды ниже требуют неизменяемую переменную.
replace(send,
        "        boolean notify = sendMessageParams.notify;\n"
        "        int scheduleDate = sendMessageParams.scheduleDate;\n",
        "        boolean notify = sendMessageParams.notify && !SafeGramTweaks.get(SafeGramTweaks.SILENT);\n"
        "        // «Призрак»: через отложенные сообщения, чтобы не появляться в сети.\n"
        "        int scheduleDate = sendMessageParams.scheduleDate != 0 || sendMessageParams.retryMessageObject != null\n"
        "                || sendMessageParams.sendingStory != null || sendMessageParams.replyToStoryItem != null\n"
        "                || sendMessageParams.quick_reply_shortcut != null || sendMessageParams.sendMessageChatArguments != null\n"
        "                && (sendMessageParams.sendMessageChatArguments.welcomeMessageChatId != 0\n"
        "                || sendMessageParams.sendMessageChatArguments.quickReplyShortcut != null)\n"
        "                ? sendMessageParams.scheduleDate\n"
        "                : SafeGramTweaks.ghostSchedule(currentAccount, sendMessageParams.peer);\n")
# Отложенное «Призраком» всё равно считается отправкой владельца.
replace(send,
        "        if (scheduleDate == 0 && retryMessageObject == null && peer != 0 && !SafeGramAutoReply.isSending()) {\n",
        "        if (sendMessageParams.scheduleDate == 0 && retryMessageObject == null && peer != 0 && !SafeGramAutoReply.isSending()) {\n")

stories = ui / "Stories/StoryViewer.java"
replace(stories,
        "    public void open(int account, Context context, TL_stories.StoryItem storyItem, ArrayList<Long> peerIds, int position, StoriesController.StoriesList storiesList, TL_stories.PeerStories userStories, PlaceProvider placeProvider, boolean reversed) {\n",
        "    public void open(int account, Context context, TL_stories.StoryItem storyItem, ArrayList<Long> peerIds, int position, StoriesController.StoriesList storiesList, TL_stories.PeerStories userStories, PlaceProvider placeProvider, boolean reversed) {\n"
        f"        if ({TWEAKS}.askGhost(context, () -> open(account, context, storyItem, peerIds, position, storiesList, userStories, placeProvider, reversed))) {{\n"
        "            return;\n"
        "        }\n")

dialogs = ui / "DialogsActivity.java"
replace(dialogs,
        "    public ArrayList<TLRPC.Dialog> getDialogsArray(int currentAccount, int dialogsType, int folderId, boolean frozen) {\n",
        "    public ArrayList<TLRPC.Dialog> getDialogsArray(int currentAccount, int dialogsType, int folderId, boolean frozen) {\n"
        f"        return {CHATS}.filter(currentAccount, safeGramAllDialogs(currentAccount, dialogsType, folderId, frozen));\n"
        "    }\n\n"
        "    private ArrayList<TLRPC.Dialog> safeGramAllDialogs(int currentAccount, int dialogsType, int folderId, boolean frozen) {\n")
replace(dialogs,
        "actionBar.setTitle(actionBarDefaultTitle = getString(R.string.CG_AppName), statusDrawable, true);",
        f"actionBar.setTitle(actionBarDefaultTitle = {TWEAKS}.title(currentAccount, getString(R.string.CG_AppName)), statusDrawable, true);")

# Список без скрытых — копия, поэтому перестановку закреплённых надо донести до настоящего списка.
replace(ui / "Adapters/DialogsAdapter.java",
        "        Collections.swap(dialogs, fromIndex, toIndex);\n        updateList(null);\n",
        "        Collections.swap(dialogs, fromIndex, toIndex);\n"
        f"        if ({CHATS}.any()) {{\n"
        "            MessagesController.getInstance(currentAccount).sortDialogs(null);\n"
        "        }\n"
        "        updateList(null);\n")

replace(messenger / "NotificationsController.java",
        "                final MessageObject messageObject = messageObjects.get(i);\n",
        "                final MessageObject messageObject = messageObjects.get(i);\n"
        "                if (SafeGramHiddenChats.isHidden(currentAccount, messageObject.getDialogId())) {\n"
        "                    continue;\n"
        "                }\n")
replace(messenger / "MediaDataController.java",
        "                hintsFinal.add(hints.get(a));\n",
        "                if (SafeGramHiddenChats.isHidden(currentAccount, MessageObject.getPeerId(hints.get(a).peer))) {\n"
        "                    continue;\n"
        "                }\n"
        "                hintsFinal.add(hints.get(a));\n")

entry = preferences / "CGPreferencesEntry.java"
replace(entry, "    private final int voiceRow = 15;\n",
        "    private final int voiceRow = 15;\n    private final int extraRow = 16;\n")
replace(entry,
        "                        \"Голосовые и кружки\",\n                        true\n                )\n        );\n",
        "                        \"Голосовые и кружки\",\n                        true\n                )\n        );\n"
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        extraRow,\n"
        "                        IconBackgroundColors.ORANGE.top, IconBackgroundColors.ORANGE.bottom,\n"
        "                        R.drawable.msg_discussion,\n"
        "                        \"Ещё функции\",\n"
        "                        \"Чаты, шаблоны, скрытый раздел\",\n"
        "                        true\n"
        "                )\n"
        "        );\n")
replace(entry, "        if (item.id == hiddenRow) {\n",
        "        if (item.id == extraRow) {\n"
        "            presentFragment(new SafeGramExtraPreferencesEntry());\n"
        "        } else if (item.id == hiddenRow) {\n")
print("videos2: ok")
