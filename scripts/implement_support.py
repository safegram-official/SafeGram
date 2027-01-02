#!/usr/bin/env python3
"""Экран «Варианты поддержки» SafeGram и входы в него.

Usage: implement_support.py <prepared-upstream-directory>
"""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
client = root / "TMessagesProj/src/main/java/com/safegram/client"
preferences = client / "preferences"


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"support: {path.name}: ожидалось одно совпадение, найдено {found}: {old[:90]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


shutil.copyfile(overlay / "SafeGramSupportActivity.java", preferences / "SafeGramSupportActivity.java")

replace(preferences / "SafeGramPreferencesNavigator.kt",
        "fragment // SafeGram takes no donations",
        "SafeGramSupportActivity().also(fragment::presentFragment)")

# Настройки SafeGram: строка поддержки над «О приложении».
replace(preferences / "CGPreferencesEntry.java",
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        aboutRow,\n",
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        supportRow,\n"
        "                        0xFF7030C4, 0xFF3A166C,\n"
        "                        R.drawable.settings_support_filled_solar,\n"
        '                        "Поддержать SafeGram",\n'
        '                        "Значок рядом с вашим именем",\n'
        "                        true\n"
        "                )\n"
        "                .slug(DeeplinkHelper.DeepLinksRepo.CG_Support)\n"
        "        );\n"
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        aboutRow,\n")

# «О приложении»: кнопка поддержки внизу.
replace(preferences / "AboutPreferencesEntry.java",
        "        donateView.setVisibility(View.GONE);\n",
        "        donateView.setVisibility(View.VISIBLE);\n")

print("support: ok")
