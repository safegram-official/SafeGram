#!/usr/bin/env python3
"""Смена голоса, скрытые аккаунты и блокировщик ссылок."""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
messenger = java / "org/telegram/messenger"
ui = java / "org/telegram/ui"
preferences = java / "com/safegram/client/preferences"

MESSENGER = "org.telegram.messenger"
HIDDEN = MESSENGER + ".SafeGramHidden"
VOICE = MESSENGER + ".SafeGramVoice"


def replace(path, old, new, count=1):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"videos: {path.name}: ожидалось {count} совпадений, найдено {found}: {old[:90]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


for name in ("SafeGramVoiceDsp", "SafeGramVoice", "SafeGramHidden"):
    shutil.copyfile(overlay / f"{name}.java", messenger / f"{name}.java")
for name in ("SafeGramVoicePreferencesEntry", "SafeGramHiddenPreferencesEntry"):
    shutil.copyfile(overlay / f"{name}.java", preferences / f"{name}.java")

# ---------------------------------------------------------------- смена голоса
media = messenger / "MediaController.java"
replace(media,
        "                if (len > 0) {\n"
        "                    buffer.limit(len);\n"
        "                    VoiceLiveTap.feed(buffer, len, sampleRate, VoiceLiveTap.SOURCE_LEGACY);",
        "                if (len > 0) {\n"
        "                    final int safeGramRead = len;\n"
        "                    buffer.limit(len);\n"
        "                    VoiceLiveTap.feed(buffer, len, sampleRate, VoiceLiveTap.SOURCE_LEGACY);")
replace(media,
        "                    double sum = 0;\n"
        "                    try {\n"
        "                        long newSamplesCount = samplesCount + len / 2;\n",
        "                    len = SafeGramVoice.apply(SafeGramVoice.MESSAGE, audioRecorder, buffer, len, voiceOutChannels, sampleRate);\n"
        "                    buffer.limit(len);\n"
        "                    double sum = 0;\n"
        "                    try {\n"
        "                        long newSamplesCount = samplesCount + len / 2;\n")
replace(media,
        "final boolean flush = len != buffer.capacity();",
        "final boolean flush = safeGramRead != buffer.capacity();")

capture = java / "org/telegram/utils/recorder/audio/AudioCapture.java"
replace(capture,
        "SOURCE_V2); // [VOICE-LIVE] live transcript tap (no-op without a sink)\n",
        "SOURCE_V2); // [VOICE-LIVE] live transcript tap (no-op without a sink)\n"
        f"            bytesRead = {VOICE}.apply({VOICE}.MESSAGE, audioRecord, chunk, bytesRead, 1, SAMPLE_RATE);\n"
        "            chunk.limit(bytesRead);\n")

video = java / "org/telegram/utils/recorder/round/RoundVideoCodecRecorder.java"
replace(video,
        "                int framesRead = bytesRead / (AUDIO_BYTES_PER_FRAME * outChannels);\n",
        f"                {VOICE}.apply({VOICE}.VIDEO, audioRecord, buffer, bytesRead, outChannels, AUDIO_SAMPLE_RATE);\n"
        "                int framesRead = bytesRead / (AUDIO_BYTES_PER_FRAME * outChannels);\n")
# Буфер кодека может иметь другой порядок байт: PCM всегда little-endian.
replace(messenger / "SafeGramVoice.java",
        "            int count = bytes / 2;\n",
        "            buffer = buffer.duplicate().order(java.nio.ByteOrder.LITTLE_ENDIAN);\n"
        "            int count = bytes / 2;\n")

# ---------------------------------------------------------------- скрытые аккаунты
def skip_hidden(path, variable, old, count=1):
    """Дописывает к условию «аккаунт вошёл» проверку, что он не скрыт."""
    check = f"UserConfig.getInstance({variable}).isClientActivated()"
    new = old.replace(check, f"{check} && !{HIDDEN}.isHidden({variable})")
    if new == old:
        raise SystemExit(f"videos: нет проверки в {old!r}")
    replace(path, old, new, count)


ADDING = "            if (UserConfig.getInstance(a).isClientActivated()) {\n                accountNumbers.add(a);\n"
skip_hidden(ui / "MainTabsActivity.java", "a", ADDING, 2)
skip_hidden(ui / "DialogsActivity.java", "a", ADDING)
skip_hidden(ui / "SettingsActivity.java", "a",
            "            if (UserConfig.getInstance(a).isClientActivated()) {\n                activeAccounts++;\n")
skip_hidden(ui / "SettingsActivity.java", "a",
            "            if (UserConfig.getInstance(a).isClientActivated()) {\n"
            "                if (activeAccounts >= 3 || currentAccount != a) {\n")
replace(ui / "SettingsActivity.java",
        "!UserConfig.getInstance(a).isClientActivated()) {\n                        continue;\n",
        f"!UserConfig.getInstance(a).isClientActivated() || {HIDDEN}.isHidden(a)) {{\n                        continue;\n")
skip_hidden(ui / "UserInfoActivity.java", "a", "if (UserConfig.getInstance(a).isClientActivated()/* && currentAccount != a*/) {")
replace(ui / "Components/AlertsCreator.java",
        "            TLRPC.User u = UserConfig.getInstance(a).getCurrentUser();\n"
        "            if (u != null) {\n"
        "                AccountSelectCell cell",
        "            TLRPC.User u = UserConfig.getInstance(a).getCurrentUser();\n"
        f"            if (u != null && !{HIDDEN}.isHidden(a)) {{\n"
        "                AccountSelectCell cell")
skip_hidden(ui / "WearAuthSheet.java", "a", "if (UserConfig.getInstance(a).isClientActivated()")
skip_hidden(ui / "OAuthSheet.java", "a", "if (UserConfig.getInstance(a).isClientActivated() && ")
skip_hidden(ui / "OAuthSheet.java", "i", "if (UserConfig.getInstance(i).isClientActivated() && ")

# Долгое нажатие на «Добавить аккаунт».
replace(ui / "MainTabsActivity.java",
        "        }\n\n        if (BuildConfig.DEBUG_PRIVATE_VERSION) {\n"
        "            o.add(R.drawable.menu_download_round, \"Dump Canvas\"",
        "            final org.telegram.ui.ActionBar.ActionBarMenuSubItem safeGramAdd = o.getLast();\n"
        "            if (safeGramAdd != null) {\n"
        "                safeGramAdd.setOnLongClickListener(v -> {\n"
        f"                    if (!{HIDDEN}.hasCode()) {{\n"
        "                        return false;\n"
        "                    }\n"
        "                    o.dismiss();\n"
        "                    com.safegram.client.preferences.SafeGramHiddenPreferencesEntry.toggleByLongPress(this);\n"
        "                    return true;\n"
        "                });\n"
        "            }\n"
        "        }\n\n        if (BuildConfig.DEBUG_PRIVATE_VERSION) {\n"
        "            o.add(R.drawable.menu_download_round, \"Dump Canvas\"")

notifications = messenger / "NotificationsController.java"
replace(notifications,
        "!SharedConfig.showNotificationsForAllAccounts && currentAccount != UserConfig.selectedAccount) {\n"
        "            dismissNotification();\n",
        "!SharedConfig.showNotificationsForAllAccounts && currentAccount != UserConfig.selectedAccount\n"
        "                || SafeGramHidden.muted(currentAccount)) {\n"
        "            dismissNotification();\n")
replace(notifications,
        "            final NotificationsController controller = getInstance(a);\n"
        "            if (!controller.showBadgeNumber) {\n",
        "            if (SafeGramHidden.muted(a)) {\n"
        "                continue;\n"
        "            }\n\n"
        "            final NotificationsController controller = getInstance(a);\n"
        "            if (!controller.showBadgeNumber) {\n")

# Ярлыки «Поделиться» не должны показывать чаты скрытого аккаунта.
replace(messenger / "MediaDataController.java",
        "        if (SharedConfig.passcodeHash.length() <= 0) {\n"
        "            for (int a = 0; a < hints.size(); a++) {\n"
        "                hintsFinal.add(hints.get(a));\n",
        "        if (SharedConfig.passcodeHash.length() <= 0 && !SafeGramHidden.marked(currentAccount)) {\n"
        "            for (int a = 0; a < hints.size(); a++) {\n"
        "                hintsFinal.add(hints.get(a));\n")

launch = ui / "LaunchActivity.java"
replace(launch,
        "        AndroidUtilities.checkDisplaySize(this, getResources().getConfiguration());\n"
        "        currentAccount = UserConfig.selectedAccount;\n",
        "        AndroidUtilities.checkDisplaySize(this, getResources().getConfiguration());\n"
        f"        {HIDDEN}.startOnVisible();\n"
        "        currentAccount = UserConfig.selectedAccount;\n")
replace(launch,
        "    protected void onStop() {\n        super.onStop();\n",
        "    protected void onStop() {\n        super.onStop();\n"
        f"        if (!isChangingConfigurations()) {HIDDEN}.background();\n")
replace(launch,
        "    protected void onResume() {\n        super.onResume();\n",
        "    protected void onResume() {\n        super.onResume();\n"
        f"        {HIDDEN}.foreground();\n")

# ---------------------------------------------------------------- строки в настройках SafeGram
entry = preferences / "CGPreferencesEntry.java"
replace(entry, "    private final int autoReplyRow = 13;\n",
        "    private final int autoReplyRow = 13;\n"
        "    private final int hiddenRow = 14;\n"
        "    private final int voiceRow = 15;\n")


def row(name, color, icon, title, subtitle):
    return ("        items.add(\n"
            "                SettingsActivity.SettingCell.Factory.of(\n"
            f"                        {name},\n"
            f"                        IconBackgroundColors.{color}.top, IconBackgroundColors.{color}.bottom,\n"
            f"                        R.drawable.{icon},\n"
            f"                        \"{title}\",\n"
            f"                        \"{subtitle}\",\n"
            "                        true\n"
            "                )\n"
            "        );\n")


replace(entry,
        "                        \"Ответ, когда вы не можете\",\n"
        "                        true\n"
        "                )\n"
        "        );\n",
        "                        \"Ответ, когда вы не можете\",\n"
        "                        true\n"
        "                )\n"
        "        );\n"
        + row("hiddenRow", "ORANGE", "msg_discussion", "Скрытые аккаунты", "Спрятать аккаунт под кодом")
        + row("voiceRow", "ORANGE", "msg_discussion", "Изменение голоса", "Голосовые и кружки"))
replace(entry, "        if (item.id == autoReplyRow) {\n",
        "        if (item.id == hiddenRow) {\n"
        "            SafeGramHiddenPreferencesEntry.open(this);\n"
        "        } else if (item.id == voiceRow) {\n"
        "            presentFragment(new SafeGramVoicePreferencesEntry());\n"
        "        } else if (item.id == autoReplyRow) {\n")

# ---------------------------------------------------------------- блокировщик ссылок
privacy = preferences / "PrivacyPreferencesEntry.java"
replace(privacy, "    private final int safeGramCodesRow = 201;\n",
        "    private final int safeGramCodesRow = 201;\n"
        "    private final int safeGramLinksRow = 204;\n")
replace(privacy,
        "        items.add(UItem.asShadow(\"Свой код для каждого аккаунта и код для выхода из всех аккаунтов.\"));\n",
        "        items.add(UItem.asShadow(\"Свой код для каждого аккаунта и код для выхода из всех аккаунтов.\"));\n"
        "        items.add(SettingsHelper.asSwitchCG(safeGramLinksRow, \"Блокировщик ссылок\",\n"
        "                        \"Приглашения и рекламные ссылки из других приложений\")\n"
        f"                .setChecked({MESSENGER}.SafeGramLinks.enabled()));\n")
replace(privacy, "        if (item.id == safeGramCodesRow) {\n",
        "        if (item.id == safeGramLinksRow) {\n"
        f"            {MESSENGER}.SafeGramLinks.setEnabled(!{MESSENGER}.SafeGramLinks.enabled());\n"
        "            updateRows(true);\n"
        "        } else if (item.id == safeGramCodesRow) {\n")
shutil.copyfile(overlay / "SafeGramLinks.java", messenger / "SafeGramLinks.java")
replace(launch,
        "                    final LinkManager linkManager = new LinkManager(this, intentAccount[0], progress, openedTelegram);\n"
        "                    if (linkManager.handle(data)) {\n",
        "                    final LinkManager linkManager = new LinkManager(this, intentAccount[0], progress, openedTelegram);\n"
        f"                    if ({MESSENGER}.SafeGramLinks.blocks(this, intent, data)) {{\n"
        "                        // Ссылка не открывается.\n"
        "                    } else if (linkManager.handle(data)) {\n")
print("videos: ok")
