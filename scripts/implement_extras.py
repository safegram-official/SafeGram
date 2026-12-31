#!/usr/bin/env python3
"""Чтение после ответа, подтверждения перед стикером/GIF, очистка метаданных фото."""
import re
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
messenger = java / "org/telegram/messenger"
preferences = java / "com/safegram/client/preferences"


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"extras: {path.name}: ожидалось 1 совпадение, найдено {found}: {old[:80]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


shutil.copyfile(overlay / "SafeGramSendTools.java", messenger / "SafeGramSendTools.java")
shutil.copyfile(overlay / "SafeGramSpyPreferencesEntry.java", preferences / "SafeGramSpyPreferencesEntry.java")

replace(messenger / "MessagesController.java",
        "    private void completeReadTask(ReadTask task) {\n",
        """    /** Отмечает чат прочитанным на сервере по просьбе владельца (Ghost Mode, «читать после ответа»). */
    public void safeGramReadNow(long dialogId) {
        if (DialogObject.isEncryptedDialog(dialogId)) {
            return;
        }
        TLRPC.Dialog dialog = dialogs_dict.get(dialogId);
        TLRPC.InputPeer inputPeer = getInputPeer(dialogId);
        if (dialog == null || dialog.top_message <= 0 || inputPeer == null) {
            return;
        }
        TLObject req;
        if (inputPeer instanceof TLRPC.TL_inputPeerChannel) {
            TLRPC.TL_channels_readHistory request = new TLRPC.TL_channels_readHistory();
            request.channel = getInputChannel(-dialogId);
            request.max_id = dialog.top_message;
            req = request;
        } else {
            TLRPC.TL_messages_readHistory request = new TLRPC.TL_messages_readHistory();
            request.peer = inputPeer;
            request.max_id = dialog.top_message;
            req = request;
        }
        getConnectionsManager().sendRequest(req, (response, error) -> {
            if (error == null && response instanceof TLRPC.TL_messages_affectedMessages) {
                TLRPC.TL_messages_affectedMessages res = (TLRPC.TL_messages_affectedMessages) response;
                processNewDifferenceParams(-1, res.pts, -1, res.pts_count);
            }
        });
    }

    private void completeReadTask(ReadTask task) {
""")

send = messenger / "SendMessagesHelper.java"
replace(send,
        "        TL_iv.RichMessage richMessage = sendMessageParams.richMessage;\n",
        "        TL_iv.RichMessage richMessage = sendMessageParams.richMessage;\n"
        "        if (scheduleDate == 0 && retryMessageObject == null && peer != 0) {\n"
        "            SafeGramGhost.afterSend(currentAccount, peer);\n"
        "        }\n")
text = send.read_text(encoding="utf-8")
head = ("    public int sendMessage(ArrayList<MessageObject> messages, final long peer, boolean forwardFromMyName, "
        "boolean hideCaption, boolean notify, int scheduleDate, MessageObject replyToTopMsg, int video_timestamp, long payStars) {\n")
replace(send, head, head +
        "        if (scheduleDate == 0 && peer != 0 && messages != null && !messages.isEmpty()) {\n"
        "            SafeGramGhost.afterSend(currentAccount, peer);\n"
        "        }\n")
replace(send,
        "        final File f = new File(path);\n        if (!f.exists() || f.length() == 0) {\n"
        "            return ERROR_TYPE_UNSUPPORTED;\n        }\n\n        if (!FileLoader.checkUploadFileSize(",
        "        String safeGramClean = SafeGramSendTools.cleanCopy(path, FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE));\n"
        "        if (safeGramClean != null) {\n"
        "            path = safeGramClean;\n"
        "            originalPath = safeGramClean;\n"
        "        }\n"
        "        final File f = new File(path);\n        if (!f.exists() || f.length() == 0) {\n"
        "            return ERROR_TYPE_UNSUPPORTED;\n        }\n\n        if (!FileLoader.checkUploadFileSize(")

enter = java / "org/telegram/ui/Components/ChatActivityEnterView.java"
sticker_head = ("    public void onStickerSelected(TLRPC.Document sticker, String query, Object parent, MessageObject.SendAnimationData "
                "sendAnimationData, boolean clearsInputField, boolean notify, int scheduleDate, int scheduleRepeatPeriod) {\n"
                "        if (isLiveComment) return;\n")
replace(enter, sticker_head, sticker_head +
        "        if (safeGramAsk(org.telegram.messenger.SafeGramSendTools.CONFIRM_STICKER, scheduleDate, \"Отправить этот стикер?\",\n"
        "                () -> onStickerSelected(sticker, query, parent, sendAnimationData, clearsInputField, notify, scheduleDate, scheduleRepeatPeriod))) {\n"
        "            return;\n"
        "        }\n")
replace(enter,
        "            public void onGifSelected(View view, Object gif, String query, Object parent, boolean notify, int scheduleDate, "
        "int scheduleRepeatPeriod, MediaController.PhotoEntry entry, boolean invertMedia) {\n",
        "            public void onGifSelected(View view, Object gif, String query, Object parent, boolean notify, int scheduleDate, "
        "int scheduleRepeatPeriod, MediaController.PhotoEntry entry, boolean invertMedia) {\n"
        "                if (safeGramAsk(org.telegram.messenger.SafeGramSendTools.CONFIRM_GIF, scheduleDate, \"Отправить эту GIF?\",\n"
        "                        () -> onGifSelected(view, gif, query, parent, notify, scheduleDate, scheduleRepeatPeriod, entry, invertMedia))) {\n"
        "                    return;\n"
        "                }\n")
# Вспомогательный метод ставим перед аннотацией @Override, а не между ней и методом.
annotated = "    @Override\n" + sticker_head if "    @Override\n" + sticker_head in enter.read_text(encoding="utf-8") else sticker_head
replace(enter, annotated,
        """    private boolean safeGramConfirmed;

    /** true — показан вопрос, отправку надо прервать; после «Отправить» действие повторится. */
    private boolean safeGramAsk(String key, int scheduleDate, String question, Runnable send) {
        if (safeGramConfirmed || parentActivity == null || !org.telegram.messenger.SafeGramSendTools.get(key)
                || isInScheduleMode() && scheduleDate == 0) {
            return false;
        }
        new org.telegram.ui.ActionBar.AlertDialog.Builder(parentActivity, resourcesProvider)
                .setTitle("Подтверждение")
                .setMessage(question)
                .setPositiveButton("Отправить", (dialog, which) -> {
                    safeGramConfirmed = true;
                    try {
                        send.run();
                    } finally {
                        safeGramConfirmed = false;
                    }
                })
                .setNegativeButton("Отмена", null)
                .show();
        return true;
    }

""" + annotated)

settings = preferences / "CGPreferencesEntry.java"
replace(settings,
        "    private final int ghostRow = 11;\n",
        "    private final int ghostRow = 11;\n    private final int spyRow = 12;\n")
replace(settings,
        "        if (item.id == ghostRow) {\n",
        "        if (item.id == spyRow) {\n"
        "            presentFragment(new SafeGramSpyPreferencesEntry());\n"
        "        } else if (item.id == ghostRow) {\n")
replace(settings,
        "                        \"Скрыть прочтение, «в сети» и набор текста\",\n"
        "                        true\n"
        "                )\n"
        "        );\n",
        "                        \"Скрыть прочтение, «в сети» и набор текста\",\n"
        "                        true\n"
        "                )\n"
        "        );\n"
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        spyRow,\n"
        "                        IconBackgroundColors.BLUE_DEEP.top, IconBackgroundColors.BLUE_DEEP.bottom,\n"
        "                        R.drawable.msg_delete,\n"
        "                        \"Шпион\",\n"
        "                        \"Удалённые и изменённые сообщения\",\n"
        "                        true\n"
        "                )\n"
        "        );\n")
# Вся строка «Настройки SafeGram» в шапку не помещается рядом с двумя кнопками.
replace(settings,
        "        return getString(R.string.CGP_AdvancedSettings);\n",
        "        return \"SafeGram\";\n")

# «Отправка и файлы» — переключатели в разделе «Основные».
general = preferences / "GeneralPreferencesEntry.java"
replace(general,
        "    private final int animationsRow = 1;\n",
        "    private final int confirmStickerRow = 101;\n"
        "    private final int confirmGifRow = 102;\n"
        "    private final int stripMetadataRow = 103;\n\n"
        "    private final int animationsRow = 1;\n")
rows = ""
for row, key, title, subtitle in (
        ("confirmStickerRow", "CONFIRM_STICKER", "Стикеры", "Спрашивать перед отправкой"),
        ("confirmGifRow", "CONFIRM_GIF", "GIF", "Спрашивать перед отправкой"),
        ("stripMetadataRow", "STRIP_METADATA", "Убирать данные из фото", "Геолокация, модель телефона, дата")):
    if key == "CONFIRM_STICKER":
        rows += "        items.add(UItem.asHeader(\"Подтверждение отправки\"));\n"
    if key == "STRIP_METADATA":
        rows += ("        items.add(UItem.asShadow(\"Защищает от случайного нажатия.\"));\n\n"
                 "        items.add(UItem.asHeader(\"Приватность файлов\"));\n")
    rows += (f"        items.add(SettingsHelper.asSwitchCG({row}, \"{title}\", \"{subtitle}\")\n"
             f"                .setChecked(org.telegram.messenger.SafeGramSendTools.get(org.telegram.messenger.SafeGramSendTools.{key})));\n")
rows += ("        items.add(UItem.asShadow(\"Действует на фото JPEG, которые вы отправляете файлом. \"\n"
         "                + \"Видео, PNG, HEIC и другие файлы не меняются.\"));\n\n")
replace(general,
        "        items.add(UItem.asHeader(getString(R.string.LiteMode)));\n",
        rows + "        items.add(UItem.asHeader(getString(R.string.LiteMode)));\n")
replace(general,
        "        if (item.id == animationsRow) {\n",
        "        if (item.id == confirmStickerRow || item.id == confirmGifRow || item.id == stripMetadataRow) {\n"
        "            String key = item.id == confirmStickerRow ? org.telegram.messenger.SafeGramSendTools.CONFIRM_STICKER\n"
        "                    : item.id == confirmGifRow ? org.telegram.messenger.SafeGramSendTools.CONFIRM_GIF\n"
        "                    : org.telegram.messenger.SafeGramSendTools.STRIP_METADATA;\n"
        "            org.telegram.messenger.SafeGramSendTools.set(key, !org.telegram.messenger.SafeGramSendTools.get(key));\n"
        "            updateRows(true);\n"
        "        } else if (item.id == animationsRow) {\n")

# Всё про удалённые и изменённые сообщения переехало в «Шпион».
deleted = messenger / "SafeGramDeletedMessages.java"
replace(deleted,
        "    public static boolean isEnabled() { return prefs().getBoolean(ENABLED, true); }\n",
        "    public static boolean isEnabled() { return prefs().getBoolean(ENABLED, true); }\n"
        "    public static Runnable onEnabledChanged;\n"
        "    public static void setEnabled(boolean value) {\n"
        "        prefs().edit().putBoolean(ENABLED, value).apply();\n"
        "        if (onEnabledChanged != null) onEnabledChanged.run();\n"
        "    }\n")
replace(deleted,
        "                            prefs().edit().putBoolean(ENABLED, !isEnabled()).apply();\n",
        "                            setEnabled(!isEnabled());\n")


def cut(path, pattern):
    text, found = re.subn(pattern, "", path.read_text(encoding="utf-8"), flags=re.S)
    if found != 1:
        raise SystemExit(f"extras: {path.name}: не удалось убрать строку: {pattern[:60]!r}")
    path.write_text(text, encoding="utf-8")


cut(preferences / "AppearancePreferencesEntry.java",
    r"        items\.add\(UItem\.asButton\(deletedMessagesRow,.*?\.slug\(\"deletedMessagesHistory\"\)\n        \);\n")
cut(preferences / "MessagesAndProfilesPreferencesEntry.java",
    r"            items\.add\(SettingsHelper\.asSwitchCG\(editedMessageHistorySwitchRow,.*?\.slug\(\"editedMessageHistory\"\)\n            \);\n")

print("extras: ok")
