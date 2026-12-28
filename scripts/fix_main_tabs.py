#!/usr/bin/env python3
"""Makes the bottom tabs organizer really control the bottom bar.

* The search button read its own switch that nothing ever turned off, so hiding
  it in the organizer only dimmed the preview. It now follows the saved order.
* Hiding the whole bar no longer throws away the saved order.
* Hold-and-drag reordering with animation, and a «reset to default» button.

Usage: fix_main_tabs.py <prepared-upstream-directory>
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

CLIENT = "TMessagesProj/src/main/java/com/safegram/client"
MANAGER = f"{CLIENT}/core/ui/mainTabs/MainTabsManager.kt"
CONFIG = f"{CLIENT}/core/configs/SafeGramAppearanceConfig.kt"
PREFS = f"{CLIENT}/preferences/tabs/MainTabsPreferencesEntry.java"
PREVIEW = f"{CLIENT}/preferences/tabs/MainTabsPreviewCell.java"
RES = "TMessagesProj/src/main/res-safegram"

DEFAULT_ORDER = "SETTINGS,CHATS,!PROFILE,!CONTACTS,!CALLS,SEARCH"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"{path}: expected one match, found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    root = Path(sys.argv[1])
    manager, config, prefs = root / MANAGER, root / CONFIG, root / PREFS

    # One source of truth for the search button: the saved tab order.
    replace_once(config,
                 'var showSearchInTabs by sharedPreferences.boolean("AP_ShowSearchInTabs_New", true)',
                 'val showSearchInTabs: Boolean\n'
                 '        get() = !mainTabsOrder.orEmpty().split(",").contains("!SEARCH")')

    # With the bar hidden only Settings and Chats exist; the saved order stays untouched.
    replace_once(manager,
                 "        val enabled = loadTabs().filter { it.enabled }\n",
                 "        val enabled = if (SafeGramAppearanceConfig.showMainTabs) {\n"
                 "            loadTabs().filter { it.enabled }\n"
                 "        } else {\n"
                 "            listOf(Tab(TabType.SETTINGS, true), Tab(TabType.CHATS, true))\n"
                 "        }\n")
    replace_once(manager,
                 'private const val DEFAULT_ORDER = "SETTINGS,CHATS,PROFILE,!CONTACTS,!CALLS,SEARCH"',
                 f'private const val DEFAULT_ORDER = "{DEFAULT_ORDER}"')

    # Organizer screen.
    replace_once(prefs, "    private final int forceOpenChats = 5;\n",
                 "    private final int forceOpenChats = 5;\n"
                 "    private final int resetRow = 6;\n"
                 "    private boolean searchShown = SafeGramAppearanceConfig.INSTANCE.getShowSearchInTabs();\n")
    replace_once(prefs,
                 "            items.add(UItem.asShadow(getString(R.string.CP_MainTabs_Layout_Desc)));\n",
                 "            items.add(UItem.asShadow(getString(R.string.CP_MainTabs_Layout_Desc)));\n\n"
                 "            items.add(UItem.asButton(resetRow, getString(R.string.CP_MainTabs_Reset)).accent());\n"
                 "            items.add(UItem.asShadow(null));\n"
                 "            if (!SafeGramAppearanceConfig.INSTANCE.getShowSearchInTabs()) return;\n")
    replace_once(prefs,
                 "            if (!SafeGramAppearanceConfig.INSTANCE.getShowMainTabs()) {\n"
                 "                resetMainTabsOrder();\n"
                 "            } else {\n"
                 "                onTabsChanged();\n"
                 "            }\n",
                 "            onTabsChanged();\n")
    replace_once(prefs,
                 "            SettingsHelper.updateCheckState(view, SafeGramAppearanceConfig.INSTANCE.getOpenSettingsBySwipe());\n\n"
                 "            resetMainTabsOrder();\n",
                 "            SettingsHelper.updateCheckState(view, SafeGramAppearanceConfig.INSTANCE.getOpenSettingsBySwipe());\n\n"
                 "            onTabsChanged();\n")
    replace_once(prefs,
                 "        } else if (item.id == forceOpenChats) {\n",
                 "        } else if (item.id == resetRow) {\n"
                 "            resetMainTabsOrder();\n"
                 "            updateRows(true);\n"
                 "        } else if (item.id == forceOpenChats) {\n")
    replace_once(prefs,
                 f'        SafeGramAppearanceConfig.INSTANCE.setMainTabsOrder("{DEFAULT_ORDER}");\n'
                 "        SafeGramAppearanceConfig.INSTANCE.setShowSearchInTabs(true);\n"
                 "        tabs.clear();\n"
                 "        tabs.addAll(MainTabsManager.INSTANCE.getAllTabs());\n",
                 f'        SafeGramAppearanceConfig.INSTANCE.setMainTabsOrder("{DEFAULT_ORDER}");\n'
                 "        SafeGramAppearanceConfig.INSTANCE.setShowMainTabsTitle(true);\n"
                 "        SafeGramAppearanceConfig.INSTANCE.setMainTabsForceOpenChats(false);\n"
                 "        tabs.clear();\n"
                 "        tabs.addAll(MainTabsManager.INSTANCE.getAllTabs());\n")
    replace_once(prefs,
                 "        MainTabsManager.INSTANCE.saveTabs(tabs);\n",
                 "        MainTabsManager.INSTANCE.saveTabs(tabs);\n"
                 "        // The search options appear and disappear together with the button.\n"
                 "        if (searchShown != SafeGramAppearanceConfig.INSTANCE.getShowSearchInTabs()) {\n"
                 "            searchShown = SafeGramAppearanceConfig.INSTANCE.getShowSearchInTabs();\n"
                 "            updateRows(true);\n"
                 "        }\n")

    shutil.copyfile(Path(__file__).resolve().parent.parent / "overlay/MainTabsPreviewCell.java", root / PREVIEW)

    for folder, text in (("values", "Reset to default"), ("values-ru", "Сбросить по умолчанию")):
        replace_once(root / RES / folder / "cg_strings.xml", "</resources>",
                     f'    <string name="CP_MainTabs_Reset">{text}</string>\n</resources>')

    print("SafeGram bottom tabs organizer fixed.")


if __name__ == "__main__":
    main()
