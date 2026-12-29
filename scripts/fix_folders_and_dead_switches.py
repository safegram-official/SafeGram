#!/usr/bin/env python3
"""«Folders at bottom» now works; switches that did nothing are removed.

The public Cherrygram source ships FoldersHelper as empty placeholders, so this
is an independent implementation on top of the hooks left in DialogsActivity.

Usage: fix_folders_and_dead_switches.py <prepared-upstream-directory>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

JAVA = "TMessagesProj/src/main/java"
CLIENT = f"{JAVA}/com/safegram/client"
UI = f"{JAVA}/org/telegram/ui"


def replace(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise SystemExit(f"{path}: expected {count} match(es), found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def regex(path: Path, pattern: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    text, found = re.subn(pattern, lambda _: new, text, flags=re.S)
    if found != 1:
        raise SystemExit(f"{path}: expected one match, found {found}: {pattern[:80]!r}")
    path.write_text(text, encoding="utf-8")


def folders(root: Path) -> None:
    helper = root / CLIENT / "core/ui/folders/FoldersHelper.kt"
    regex(helper, r"fun moveFoldersToBottom\(\) : Boolean \{\s*return false\s*\}",
          "fun moveFoldersToBottom() : Boolean {\n"
          "        return com.safegram.client.core.configs.SafeGramAppearanceConfig.foldersAtBottom\n"
          "    }")
    regex(helper, r"fun getFloatingButtonsOffset\(filterTabsView: FilterTabsView\?\) : Int \{\s*return 0\s*\}",
          "fun getFloatingButtonsOffset(filterTabsView: FilterTabsView?) : Int {\n"
          "        if (filterTabsView == null || filterTabsView.visibility != android.view.View.VISIBLE) return 0\n"
          "        return (filterTabsView.measuredHeight * filterTabsView.alpha).toInt()\n"
          "    }")
    regex(helper, r"inForwardMode: Boolean\s*\) \{\s*\}(?=\s*@RequiresApi)",
          "inForwardMode: Boolean\n"
          "    ) {\n"
          "        // A plain (not liquid glass) background: it needs no blur positions at the bottom edge.\n"
          "        val background = iBlur3FactoryFade.create(\n"
          "            filterTabsView,\n"
          "            org.telegram.ui.Components.blur3.drawable.color.impl.BlurredBackgroundProviderImpl.topPanelTabs(resourceProvider)\n"
          "        )\n"
          "        background.setRadius(org.telegram.messenger.AndroidUtilities.dp(18f).toFloat())\n"
          "        background.setPadding(org.telegram.messenger.AndroidUtilities.dp(6.666f))\n"
          "        filterTabsView.setPadding(0, org.telegram.messenger.AndroidUtilities.dp(7f), 0, org.telegram.messenger.AndroidUtilities.dp(7f))\n"
          "        filterTabsView.setBlurredBackground(background)\n"
          "        contentView.addView(\n"
          "            filterTabsView,\n"
          "            org.telegram.ui.Components.LayoutHelper.createFrame(\n"
          "                org.telegram.ui.Components.LayoutHelper.MATCH_PARENT,\n"
          "                org.telegram.ui.Components.LayoutHelper.WRAP_CONTENT.toFloat(),\n"
          "                android.view.Gravity.BOTTOM, 4f, 0f, 4f, 0f\n"
          "            )\n"
          "        )\n"
          "    }")

    dialogs = root / UI / "DialogsActivity.java"
    # Selecting chats to forward keeps folders at the top: the message field is at the bottom.
    replace(dialogs, "        foldersAtBottom = FoldersHelper.INSTANCE.moveFoldersToBottom();\n",
            "        foldersAtBottom = FoldersHelper.INSTANCE.moveFoldersToBottom() && !onlySelect;\n")
    replace(dialogs, "            if (FoldersHelper.INSTANCE.moveFoldersToBottom()) {\n",
            "            if (foldersAtBottom) {\n")
    replace(dialogs, "        final boolean reserveBottom = hasMainTabs || foldersAtBottom && !showMainTabs;\n",
            "        final boolean reserveBottom = hasMainTabs;\n")
    # The empty helper skipped all blur updates when folders were at the bottom.
    regex(dialogs, r"        if \(foldersAtBottom\) \{\s*FoldersHelper\.INSTANCE\.blur3_InvalidateBlur\(.*?\);\s*return;\s*\}\n\n", "")
    replace(dialogs, "            return navigationBarHeight + additionNavigationBarHeight;\n",
            "            return navigationBarHeight + additionNavigationBarHeight + getBottomFoldersHeight();\n")
    replace(dialogs, "    public int calculateListViewPaddingBottom() {\n",
            "    private int getBottomFoldersHeight() {\n"
            "        if (!foldersAtBottom || filterTabsView == null || filterTabsView.getVisibility() != View.VISIBLE) {\n"
            "            return 0;\n"
            "        }\n"
            "        return filterTabsView.getMeasuredHeight() > 0 ? filterTabsView.getMeasuredHeight() : dp(50);\n"
            "    }\n\n"
            "    public int calculateListViewPaddingBottom() {\n")
    # Sit above the navigation bar and the bottom tabs; move the round buttons up.
    replace(dialogs, "        FoldersHelper.INSTANCE.updateFoldersOffset(this, onlySelect);\n",
            "        if (foldersAtBottom && filterTabsView != null) {\n"
            "            filterTabsView.setTranslationY(-navigationBarHeight - additionNavigationBarHeight);\n"
            "        }\n")
    replace(dialogs,
            "            if (alphaChanged && viewPages[0] != null) {\n                viewPages[0].listView.requestLayout();\n            }\n",
            "            if (alphaChanged && viewPages[0] != null) {\n                viewPages[0].listView.requestLayout();\n            }\n"
            "            if (foldersAtBottom) {\n                updateFloatingButtonOffset();\n            }\n")

    replace(dialogs, "        float floatingButtonsOffset = FoldersHelper.INSTANCE.getFloatingButtonsOffset(filterTabsView);\n",
            "        float floatingButtonsOffset = foldersAtBottom ? FoldersHelper.INSTANCE.getFloatingButtonsOffset(filterTabsView) : 0;\n")

    # The bottom tab colours must not change just because folders moved.
    replace(root / UI / "Components/glass/GlassTabView.java",
            "private final boolean foldersAtBottom = FoldersHelper.INSTANCE.moveFoldersToBottom();",
            "private final boolean foldersAtBottom = false;")


def dead_switches(root: Path) -> None:
    menu = root / CLIENT / "preferences/MessageMenuPreferencesEntry.java"
    # Native blur.
    regex(menu, r"            if \(Build\.VERSION\.SDK_INT >= Build\.VERSION_CODES\.S\) \{\s*items\.add\(SettingsHelper\.asSwitchCG\(useNativeBlurRow.*?\);\s*\}\n", "")
    # Whole album and keyboard state.
    regex(menu, r"            items\.add\(\s*SettingsHelper\.asSwitchCG\s*\(\s*showWholeAlbumRow.*?\.slug\(\"rememberKbdState\"\)\s*\);\n", "")
    # Compact layout.
    regex(menu, r"        items\.add\(\s*SettingsHelper\.asSwitchCG\s*\(\s*messageMenuItemsCompactViewRow.*?\.slug\(\"compactMsgMenu\"\)\s*\);\n", "")
    regex(root / CLIENT / "preferences/GeneralPreferencesEntry.java",
          r"        items\.add\(SettingsHelper\.asSwitchCG\(uploadSpeedBoostRow.*?\.slug\(\"uploadSpeedBoost\"\)\s*\);\n", "")

    search = root / CLIENT / "preferences/helpers/CGSettingsSearch.java"
    for slug in ("uploadSpeedBoost", "nativeBlur", "showWholeAlbum", "rememberKbdState", "compactMsgMenu"):
        regex(search, rf"[ \t]*(?:if \([^\n]*\) )?row\(\"{slug}\",[^\n]*\n", "")


def main() -> None:
    root = Path(sys.argv[1])
    folders(root)
    dead_switches(root)
    print("SafeGram folders at bottom installed; switches without effect removed.")


if __name__ == "__main__":
    main()
