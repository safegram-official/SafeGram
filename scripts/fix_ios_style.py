#!/usr/bin/env python3
"""App-wide iOS look: switches, alerts, login, launch screen and transitions.

Appearance only. The One UI switch and other transition styles stay selectable.

Usage: fix_ios_style.py <prepared-upstream-directory>
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

JAVA = "TMessagesProj/src/main/java"
UI = f"{JAVA}/org/telegram/ui"
CONFIG = f"{JAVA}/com/safegram/client/core/configs/SafeGramAppearanceConfig.kt"
CORE_CONFIG = f"{JAVA}/com/safegram/client/core/configs/SafeGramCoreConfig.kt"


def replace(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise SystemExit(f"{path}: expected {count} match(es), found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def launch_screen(root: Path) -> None:
    """Show the SafeGram icon on the launch and welcome screens, not the cherry."""
    res = root / "TMessagesProj/src/main/res-safegram"
    logo = Path(__file__).resolve().parent.parent / "assets/branding/splash_logo.png"
    target = res / "drawable-xxxhdpi/safegram_splash_logo.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(logo, target)

    wrapper = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<bitmap xmlns:android="http://schemas.android.com/apk/res/android"\n'
        '    android:src="@drawable/safegram_splash_logo" />\n'
    )
    # Every per-icon splash variant (winter cherry, dark, palms...) is replaced too:
    # the app picks one at runtime from the selected launcher icon and the season.
    splashes = sorted((res / "drawable-v31").glob("cg_splash_animated*.xml"))
    static = res / "drawable/cg_splash_static_foreground.xml"
    if not splashes or not static.is_file():
        raise SystemExit(f"Launch screen drawables are missing under: {res}")
    for path in (*splashes, static):
        path.write_text(wrapper, encoding="utf-8")

    # The "Cherrygram" wordmark on the welcome screen and in the chat list header
    # is a vector picture, so the text rebranding does not reach it.
    main_res = root / "TMessagesProj/src/main/res/drawable"
    for name in ("telegram_logo.xml", "telegram_logo_2.xml"):
        if not (main_res / name).is_file():
            raise SystemExit(f"Wordmark drawable is missing: {main_res / name}")
        shutil.copyfile(logo.parent / name, main_res / name)
    # Round video messages get a watermark: the word and the pulsing picture.
    for source, target in (("round_video_text.png", "round_blur_overlay_text_cherry.png"),
                           ("round_video_logo.json", "round_overlay_animation_cherry.json")):
        if not (res / "raw" / target).is_file():
            raise SystemExit(f"Round video watermark is missing: {res / 'raw' / target}")
        shutil.copyfile(logo.parent / source, res / "raw" / target)
    replace(root / UI / "Stories/DialogStoriesCell.java",
            "addView(telegramLogoView, LayoutHelper.createFrame(110, 25));",
            "addView(telegramLogoView, LayoutHelper.createFrame(103, 25));")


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

    launch_screen(root)

    # Spring push/pop between screens (the iOS feel) instead of the Pixel one.
    # A value the user picked in settings is kept.
    replace(root / CORE_CONFIG,
            'int("CG_NavigationAnimation", ANIMATION_PIXEL)',
            'int("CG_NavigationAnimation", ANIMATION_SPRING)')

    print("SafeGram iOS style, switches, alerts, login, launch screen, transitions.")


if __name__ == "__main__":
    main()
