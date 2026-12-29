#!/usr/bin/env python3
"""Мелкие пункты списка beta3: контакты, ложный «PRO», русские сроки, карандаш."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
java = root / "TMessagesProj/src/main/java"
client = java / "com/safegram/client"
preferences = client / "preferences"


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"beta3 list: {path.name}: ожидалось 1 совпадение, найдено {found}: {old[:70]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


# Разработчик, информационный канал и почта на экране «О приложении».
about = preferences / "AboutPreferencesEntry.java"
replace(about,
        "    private final int safegramSourceRow = 15;\n",
        "    private final int safegramSourceRow = 15;\n"
        "    private final int developerRow = 16;\n"
        "    private final int emailRow = 17;\n")
replace(about,
        '        tikTok.add(new AboutHeaderView.Link(tikTokRow, R.drawable.msg_channel_solar, "Telegram", "@safegram_news"));\n',
        '        tikTok.add(new AboutHeaderView.Link(developerRow, R.drawable.msg_openprofile, "Разработчик", "@scam_beta"));\n'
        '        tikTok.add(new AboutHeaderView.Link(tikTokRow, R.drawable.msg_channel_solar, "Новости", "@safegram_news"));\n'
        '        tikTok.add(new AboutHeaderView.Link(emailRow, R.drawable.msg_mention, "Почта", "safegram@mail.ru"));\n')
replace(about,
        "                } else if (id == tikTokRow) {\n"
        "                    Browser.openUrl(getContext(), Constants.TIKTOK_URL);\n",
        "                } else if (id == developerRow) {\n"
        '                    getMessagesController().openByUserName("scam_beta", AboutPreferencesEntry.this, 1);\n'
        "                } else if (id == emailRow) {\n"
        '                    Browser.openUrl(getContext(), "mailto:safegram@mail.ru");\n'
        "                } else if (id == tikTokRow) {\n"
        "                    Browser.openUrl(getContext(), Constants.TIKTOK_URL);\n")
replace(about,
        "                } else if (id == tikTokRow) {\n"
        "                    AndroidUtilities.addToClipboard(Constants.TIKTOK_URL);\n",
        "                } else if (id == developerRow) {\n"
        '                    AndroidUtilities.addToClipboard("@scam_beta");\n'
        "                } else if (id == emailRow) {\n"
        '                    AndroidUtilities.addToClipboard("safegram@mail.ru");\n'
        "                } else if (id == tikTokRow) {\n"
        "                    AndroidUtilities.addToClipboard(Constants.TIKTOK_URL);\n")
replace(about,
        'getString(R.string.SafeGram_Source), "GitLab"',
        'getString(R.string.SafeGram_Source), "GitHub"')

# Фильтр сообщений бесплатный — убираем значок «PRO».
replace(preferences / "MessagesPreferencesEntry.java",
        "applyProSpan(getString(R.string.CP_Message_Filtering), getResourceProvider()),",
        "getString(R.string.CP_Message_Filtering),")

replace(preferences / "CGPreferencesEntry.java",
        'getString(R.string.EP_Category_Experimental) + " // W.I.P",',
        "getString(R.string.EP_Category_Experimental),")

# Сроки хранения удалённых сообщений по-русски.
deleted = java / "org/telegram/messenger/SafeGramDeletedMessages.java"
replace(deleted, 'getRetentionDays() + " days",', 'getRetentionDays() + " дн.",')
replace(deleted,
        'new String[] {"7 days", "30 days", "90 days"};',
        'new String[] {"7 дней", "30 дней", "90 дней"};')

# При включённой истории правок карандаш у изменённого сообщения виден всегда.
# Ширина подписи и сам значок должны проверять одно и то же условие.
pencil = "SafeGramAppearanceConfig.INSTANCE.getShowPencilIcon()"
both = f"({pencil} || SafeGramAppearanceConfig.INSTANCE.getEditedMessageHistoryEnabled())"
changed = 0
for path in (java / "org/telegram/ui/Cells/ChatMessageCell.java",
             client / "chats/helpers/ChatsHelper.java",
             client / "chats/helpers/ChatsHelper.kt",
             client / "helpers/ChatsHelper.java",
             client / "helpers/ChatsHelper.kt"):
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    changed += text.count(pencil)
    path.write_text(text.replace(pencil, both), encoding="utf-8")
if changed < 2:
    raise SystemExit(f"beta3 list: карандаш: найдено только {changed} проверок")

print("beta3 list: ok")
