#!/usr/bin/env python3
"""First stage of the app-wide iOS look: switches, alerts and login screens.

Appearance only; no behaviour changes. The One UI switch stays selectable.

Usage: fix_ios_style.py <prepared-upstream-directory>
"""

from __future__ import annotations

import sys
from pathlib import Path

JAVA = "TMessagesProj/src/main/java"
UI = f"{JAVA}/org/telegram/ui"
CONFIG = f"{JAVA}/com/safegram/client/core/configs/SafeGramAppearanceConfig.kt"


def replace(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise SystemExit(f"{path}: expected {count} match(es), found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def main() -> None:
    root = Path(sys.argv[1])

    # Switches: a full-height pill with a white knob inside.
    replace(root / CONFIG, 'boolean("AP_OneUI_SwitchStyle", true)', 'boolean("AP_OneUI_SwitchStyle", false)')
    switch = root / UI / "Components/Switch.java"
    replace(switch,
            "            thumb = AndroidUtilities.dp(20);\n"
            "            x = (getMeasuredWidth() - width) / 2;\n"
            "            y = (getMeasuredHeight() - AndroidUtilities.dpf2(14)) / 2;\n\n"
            "            tx = x + AndroidUtilities.dp(7) + (int) (AndroidUtilities.dp(17) * progress);\n",
            "            width = AndroidUtilities.dp(37);\n"
            "            thumb = AndroidUtilities.dp(22);\n"
            "            x = (getMeasuredWidth() - width) / 2;\n"
            "            y = (getMeasuredHeight() - thumb) / 2;\n\n"
            "            tx = x + thumb / 2 + (int) ((width - thumb) * progress);\n")
    replace(switch,
            "                rectF.set(x, y, x + width, y + AndroidUtilities.dpf2(14));\n"
            "                canvasToDraw.drawRoundRect(rectF, AndroidUtilities.dpf2(7), AndroidUtilities.dpf2(7), paint);\n"
            "                canvasToDraw.drawCircle(tx, ty, AndroidUtilities.dpf2(10), paint);\n",
            "                rectF.set(x, y, x + width, y + thumb);\n"
            "                canvasToDraw.drawRoundRect(rectF, thumb / 2f, thumb / 2f, paint);\n")
    replace(switch,
            "                canvasToDraw.drawCircle(tx, ty, AndroidUtilities.dp(8), paint);\n",
            "                canvasToDraw.drawCircle(tx, ty, AndroidUtilities.dpf2(9.5f), paint3);\n")

    # Plain alerts (title and text only) are centred.
    dialog = root / UI / "ActionBar/AlertDialog.java"
    replace(dialog,
            "        if (title != null) {\n            titleContainer = new FrameLayout(getContext());\n",
            "        final boolean safeGramCentered = items == null && customView == null && aboveMessageView == null\n"
            "                && secondTitle == null && subtitle == null && progressViewStyle == ALERT_TYPE_MESSAGE;\n\n"
            "        if (title != null) {\n            titleContainer = new FrameLayout(getContext());\n")
    replace(dialog,
            "topAnimationIsNew ? Gravity.CENTER_HORIZONTAL : 0, 24, 0, 24, 0));",
            "topAnimationIsNew || safeGramCentered ? Gravity.CENTER_HORIZONTAL : 0, 24, 0, 24, 0));")
    for view in ("titleTextView", "messageTextView"):
        replace(dialog,
                f"{view}.setGravity((topAnimationIsNew ? Gravity.CENTER_HORIZONTAL : LocaleController.isRTL ? Gravity.RIGHT : Gravity.LEFT) | Gravity.TOP);",
                f"{view}.setGravity((topAnimationIsNew || safeGramCentered ? Gravity.CENTER_HORIZONTAL : LocaleController.isRTL ? Gravity.RIGHT : Gravity.LEFT) | Gravity.TOP);")
    replace(dialog,
            "titleContainer.addView(titleTextView, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, (topAnimationIsNew ?",
            "titleContainer.addView(titleTextView, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, (topAnimationIsNew || safeGramCentered ?")
    replace(dialog,
            "scrollContainer.addView(messageTextView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, (topAnimationIsNew ?",
            "scrollContainer.addView(messageTextView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, (topAnimationIsNew || safeGramCentered ?")

    # Login: large titles and rounder fields.
    replace(root / UI / "LoginActivity.java",
            "titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 18);",
            "titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 26);", 6)
    replace(root / UI / "Components/OutlineTextContainerView.java",
            "canvas.drawRoundRect(rect, AndroidUtilities.dp(8), AndroidUtilities.dp(8), outlinePaint);",
            "canvas.drawRoundRect(rect, AndroidUtilities.dp(12), AndroidUtilities.dp(12), outlinePaint);")

    print("SafeGram iOS style, stage 1: switches, alerts, login.")


if __name__ == "__main__":
    main()
