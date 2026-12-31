#!/usr/bin/env python3
"""Ghost Mode: раздел с паролем и перехват отметок прочтения, «в сети», набора текста и историй."""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
messenger = java / "org/telegram/messenger"
ui = java / "org/telegram/ui"
preferences = java / "com/safegram/client/preferences"


def replace(path, old, new, count=1):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"ghost mode: {path.name}: ожидалось {count} совпадений, найдено {found}: {old[:70]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


shutil.copyfile(overlay / "SafeGramGhost.java", messenger / "SafeGramGhost.java")
shutil.copyfile(overlay / "SafeGramGhostPreferencesEntry.java", preferences / "SafeGramGhostPreferencesEntry.java")

controller = messenger / "MessagesController.java"

# Отметки прочтения (обычные чаты, каналы, комментарии; секретные чаты не трогаем).
replace(controller,
        "    private void completeReadTask(ReadTask task) {\n",
        "    private void completeReadTask(ReadTask task) {\n"
        "        if (!DialogObject.isEncryptedDialog(task.dialogId) && SafeGramGhost.hides(SafeGramGhost.READ)) {\n"
        "            return;\n"
        "        }\n")

# Прослушивание голосовых и просмотр видеосообщений.
replace(controller,
        "            markMessageAsRead(messageObject.getDialogId(), messageObject.messageOwner.random_id, Integer.MIN_VALUE);\n"
        "        } else {\n",
        "            markMessageAsRead(messageObject.getDialogId(), messageObject.messageOwner.random_id, Integer.MIN_VALUE);\n"
        "        } else if (!SafeGramGhost.hides(SafeGramGhost.LISTENED)) {\n")

# Отметка о прочтении упоминания.
replace(controller,
        "        getMessagesStorage().markMentionMessageAsRead(-channelId, mid, did);\n",
        "        getMessagesStorage().markMentionMessageAsRead(-channelId, mid, did);\n"
        "        if (SafeGramGhost.hides(SafeGramGhost.READ)) {\n"
        "            return;\n"
        "        }\n")

# Статус «в сети»: не отправляем ни «онлайн», ни «офлайн» (последний обновил бы время посещения).
replace(controller,
        "                    if (statusSettingState != 1 && (lastStatusUpdateTime == 0",
        "                    if (!SafeGramGhost.hides(SafeGramGhost.ONLINE) && statusSettingState != 1 && (lastStatusUpdateTime == 0")
replace(controller,
        "            } else if (statusSettingState != 2 && !offlineSent && ",
        "            } else if (!SafeGramGhost.hides(SafeGramGhost.ONLINE) && statusSettingState != 2 && !offlineSent && ")

# «Печатает…».
replace(controller,
        "    public boolean sendTyping(long dialogId, long threadMsgId, int action, String emojicon, int classGuid) {\n",
        "    public boolean sendTyping(long dialogId, long threadMsgId, int action, String emojicon, int classGuid) {\n"
        "        if (SafeGramGhost.hides(SafeGramGhost.TYPING)) {\n"
        "            return false;\n"
        "        }\n")

emoji = ui / "EmojiAnimationsOverlay.java"
replace(emoji,
        "        ConnectionsManager.getInstance(currentAccount).sendRequest(req, null);\n"
        "        clearSendingInfo();\n",
        "        if (!org.telegram.messenger.SafeGramGhost.hides(org.telegram.messenger.SafeGramGhost.TYPING)) {\n"
        "            ConnectionsManager.getInstance(currentAccount).sendRequest(req, null);\n"
        "        }\n"
        "        clearSendingInfo();\n")

# Отметка о прочтении геопозиции в реальном времени.
replace(messenger / "LocationController.java",
        "        lastReadLocationTime.put(dialogId, currentDate);\n",
        "        lastReadLocationTime.put(dialogId, currentDate);\n"
        "        if (SafeGramGhost.hides(SafeGramGhost.READ)) {\n"
        "            return;\n"
        "        }\n")

# Просмотры историй.
stories = ui / "Stories/StoriesController.java"
replace(stories,
        "            ConnectionsManager.getInstance(currentAccount).sendRequest(req, null);\n"
        "            NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.storiesReadUpdated);\n",
        "            if (!org.telegram.messenger.SafeGramGhost.hides(org.telegram.messenger.SafeGramGhost.STORIES)) {\n"
        "                ConnectionsManager.getInstance(currentAccount).sendRequest(req, null);\n"
        "            }\n"
        "            NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.storiesReadUpdated);\n")
replace(stories,
        "            ConnectionsManager.getInstance(currentAccount).sendRequest(req, (response, error) -> {});\n"
        "            NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.storiesReadUpdated);\n",
        "            if (!org.telegram.messenger.SafeGramGhost.hides(org.telegram.messenger.SafeGramGhost.STORIES)) {\n"
        "                ConnectionsManager.getInstance(currentAccount).sendRequest(req, (response, error) -> {});\n"
        "            }\n"
        "            NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.storiesReadUpdated);\n")

# Входы в раздел: значок призрака на главном экране и пункт меню ☰.
dialogs = ui / "DialogsActivity.java"
text = dialogs.read_text(encoding="utf-8")

start = text.index("            safeGramPrivacyItem.setOnClickListener(v -> {\n")
end = text.index("            safeGramPrivacyItem.setOnLongClickListener(", start)
text = (text[:start]
        + "            safeGramPrivacyItem.setOnClickListener(v ->\n"
        + "                    com.safegram.client.preferences.SafeGramGhostPreferencesEntry.open(DialogsActivity.this));\n"
        + text[end:])

start = text.index("        io.addChecked(\n                SafeGramPrivacyConfig.INSTANCE.getSafeGramLocalPrivacyMode(),")
end = text.index("        io.addChecked(\n                SafeGramAppearanceConfig.INSTANCE.getEditedMessageHistoryEnabled(),", start)
text = (text[:start]
        + "        io.add(R.drawable.ghost, \"Призрак\",\n"
        + "                () -> com.safegram.client.preferences.SafeGramGhostPreferencesEntry.open(this));\n"
        + text[end:])

start = text.index("    private void updateSafeGramPrivacyIcon() {\n")
end = text.index("    @Override\n", start)
text = (text[:start]
        + "    private void updateSafeGramPrivacyIcon() {\n"
        + "        if (safeGramPrivacyItem == null) {\n"
        + "            return;\n"
        + "        }\n"
        + "        boolean enabled = org.telegram.messenger.SafeGramGhost.isEnabled();\n"
        + "        safeGramPrivacyItem.setAlpha(enabled ? 1.0f : 0.62f);\n"
        + "        safeGramPrivacyItem.setIconColor(enabled ? 0xFFC6A7FF : Theme.getColor(Theme.key_dialogSearchIcon));\n"
        + "        safeGramPrivacyItem.setContentDescription(enabled ? \"Режим призрака включён\" : \"Режим призрака выключен\");\n"
        + "    }\n\n"
        + text[end:])
text = text.replace(
        "            safeGramPrivacyItem.setContentDescription(LocaleController.getString(\n"
        "                    SafeGramPrivacyConfig.INSTANCE.getSafeGramLocalPrivacyMode()\n"
        "                            ? R.string.SafeGramLocalPrivacyOn : R.string.SafeGramLocalPrivacyOff\n"
        "            ));\n",
        "            safeGramPrivacyItem.setContentDescription(\"Призрак\");\n")
dialogs.write_text(text, encoding="utf-8")

# Строка в общем разделе настроек SafeGram.
settings = preferences / "CGPreferencesEntry.java"
replace(settings,
        "    private final int alternativeSupportRow = 10;\n",
        "    private final int alternativeSupportRow = 10;\n"
        "    private final int ghostRow = 11;\n")
replace(settings,
        "        items.add(UItem.asHeader(getString(R.string.Settings)));\n",
        "        items.add(UItem.asHeader(getString(R.string.Settings)));\n"
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        ghostRow,\n"
        "                        IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom,\n"
        "                        R.drawable.ghost,\n"
        "                        \"Призрак\",\n"
        "                        \"Скрыть прочтение, «в сети» и набор текста\",\n"
        "                        true\n"
        "                )\n"
        "        );\n")
replace(settings,
        "        if (item.id == generalRow) {\n",
        "        if (item.id == ghostRow) {\n"
        "            SafeGramGhostPreferencesEntry.open(this);\n"
        "        } else if (item.id == generalRow) {\n")

print("ghost mode: ok")
