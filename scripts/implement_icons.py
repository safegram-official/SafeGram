#!/usr/bin/env python3
"""SafeGram app icons: the SafeGram plane on several colours, with matching splash screens.

The upstream chooser draws each icon from a background and a foreground, and
"splash in icon colour" picks a splash theme per icon. Both showed cherries, and
every launcher alias pointed at one and the same picture, so choosing an icon
changed nothing on the home screen.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAIN = "TMessagesProj/src/main"
UI = f"{MAIN}/java/org/telegram/ui"

# Traced from the owner's 1024 px artwork.
PLANE = ("M275.5 404.5L681 269.5C722 255.5 769 297 754.5 343L617.5 748.5C602 791 544 791 524 747"
         "C474 640 420 566 275.5 499.5C234 480 235 418 275.5 404.5Z")
VIOLET = "#FF5B25A0"

# enum entry: (resource suffix, background drawable)
ICONS = {
    "CHERRY": ("violet", "icon_background_safegram"),
    "CHERRY_NY": ("snow", "icon_background_safegram_snow"),
    "DARK_CHERRY": ("dark", "icon_background_dark"),
    "WHITE_CHERRY": ("white", "icon_background_white"),
    "LAGUNA_CHERRY": ("laguna", "icon_background_laguna"),
    "AQUA_CHERRY": ("aqua", "icon_background_aqua"),
    "GREEN_CHERRY": ("green", "icon_background_green"),
    "LAVANDA_CHERRY": ("lavanda", "icon_background_lavanda"),
    "VIOLET_SUNSET_CHERRY": ("violet_sunset", "icon_background_violet_sunset"),
    "SUNSET_CHERRY": ("sunset", "icon_background_sunset"),
    "SUNRISE_CHERRY": ("sunrise", "icon_background_sunrise"),
    "PALMS_CHERRY": ("palms", "icon_background_palms"),
}
# Upstream drawings that differ only in the cherry, so they would be duplicates.
HIDDEN = ("DARK_CHERRY_BRA", "DARK_NY", "WHITE_CHERRY_BRA", "VIOLET_SUNSET_CHERRY_BRA",
          "PALMS_CHERRY_BRA", "TURBO_CHERRY", "NOX_CHERRY")
# Splash drawable of each entry; the violet one keeps the owner's picture as is.
SPLASH = {name: suffix for name, (suffix, _) in ICONS.items() if name not in ("CHERRY", "CHERRY_NY")}
SPLASH["CHERRY_NY"] = "cherry_ny"

NS = ('xmlns:android="http://schemas.android.com/apk/res/android"\n'
      '    xmlns:aapt="http://schemas.android.com/aapt"')


def replace(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise SystemExit(f"{path}: expected {count} match(es), found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def foreground(colour: str) -> str:
    # 108 dp adaptive layer: the middle 72 dp (1024 units) is what a launcher shows.
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<vector {NS}\n'
            '    android:width="108dp"\n    android:height="108dp"\n'
            '    android:viewportWidth="1536"\n    android:viewportHeight="1536">\n'
            '    <group android:translateX="256" android:translateY="256">\n'
            f'        <path android:fillColor="{colour}" android:pathData="{PLANE}"/>\n'
            '    </group>\n</vector>\n')


def violet_gradient(size: int) -> str:
    stops = (("#FF7030C4", 0), ("#FF552398", 0.25), ("#FF3A166C", 0.5),
             ("#FF210D3E", 0.75), ("#FF0A0512", 1))
    items = "".join(f'                <item android:color="{c}" android:offset="{o}"/>\n' for c, o in stops)
    return (f'    <path android:pathData="M0 0H{size}V{size}H0z">\n'
            '        <aapt:attr name="android:fillColor">\n'
            '            <gradient android:type="linear"\n'
            f'                android:startX="{size / 6:g}" android:startY="{size / 6:g}"\n'
            f'                android:endX="{size * 5 / 6:g}" android:endY="{size * 5 / 6:g}">\n'
            f'{items}            </gradient>\n        </aapt:attr>\n    </path>\n')


def vector(size: int, body: str) -> str:
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<vector {NS}\n'
            f'    android:width="{size}dp"\n    android:height="{size}dp"\n'
            f'    android:viewportWidth="{size}"\n    android:viewportHeight="{size}">\n{body}</vector>\n')


def parse_vector(path: Path) -> tuple[float, str]:
    text = path.read_text(encoding="utf-8")
    size = re.search(r'viewportWidth="([\d.]+)"', text)
    body = re.search(r"<vector\b[^>]*>(.*)</vector>", text, re.S)
    if not size or not body:
        raise SystemExit(f"Not a vector drawable: {path}")
    return float(size.group(1)), body.group(1)


def splash(background: Path, plane: str) -> str:
    """A circle of the icon's background with the plane, like the violet splash."""
    size, body = parse_vector(background)
    # Like a launcher, show the middle two thirds of the adaptive background.
    half, r, scale = size / 2, size / 3, 640 / (size * 2 / 3)
    origin = 212 - size / 6 * scale
    circle = f"M{half - r:g} {half:g}a{r:g} {r:g} 0 1 0 {2 * r:g} 0a{r:g} {r:g} 0 1 0 -{2 * r:g} 0z"
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<vector {NS}\n'
            '    android:width="288dp"\n    android:height="288dp"\n'
            '    android:viewportWidth="1064"\n    android:viewportHeight="1064">\n'
            f'    <group android:translateX="{origin:.3f}" android:translateY="{origin:.3f}"\n'
            f'        android:scaleX="{scale:.5f}" android:scaleY="{scale:.5f}">\n'
            f'        <clip-path android:pathData="{circle}"/>\n{body}\n    </group>\n'
            '    <group android:translateX="212" android:translateY="212"\n'
            '        android:scaleX="0.625" android:scaleY="0.625">\n'
            f'        <path android:fillColor="{plane}" android:pathData="{PLANE}"/>\n'
            '    </group>\n</vector>\n')


def resources(root: Path) -> None:
    res = root / MAIN / "res-safegram"
    write(res / "drawable/safegram_icon_foreground.xml", foreground("#FFFFFFFF"))
    write(res / "drawable/safegram_icon_foreground_violet.xml", foreground(VIOLET))
    write(res / "drawable/icon_background_safegram.xml", vector(192, violet_gradient(192)))

    # The snowfall variant keeps the upstream snowflakes over the violet gradient.
    size, body = parse_vector(res / "drawable/icon_background_default_ny.xml")
    body, found = re.subn(r"\s*<path\b[^>]*>\s*<aapt:attr.*?</aapt:attr>\s*</path>", "\n", body, count=1, flags=re.S)
    if size != 108 or found != 1:
        raise SystemExit("Snowfall background has an unexpected layout")
    write(res / "drawable/icon_background_safegram_snow.xml", vector(108, violet_gradient(108) + body))

    for name, (suffix, background) in ICONS.items():
        fg = "safegram_icon_foreground_violet" if suffix == "white" else "safegram_icon_foreground"
        if suffix != "violet":
            write(res / f"drawable-anydpi-v26/ic_safegram_icon_{suffix}.xml",
                  '<?xml version="1.0" encoding="utf-8"?>\n'
                  '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                  f'    <background android:drawable="@drawable/{background}" />\n'
                  f'    <foreground android:drawable="@drawable/{fg}" />\n'
                  '</adaptive-icon>\n')
            write(res / f"drawable/ic_safegram_icon_{suffix}.xml",
                  '<?xml version="1.0" encoding="utf-8"?>\n'
                  '<layer-list xmlns:android="http://schemas.android.com/apk/res/android">\n'
                  f'    <item android:drawable="@drawable/{background}" />\n'
                  f'    <item android:drawable="@drawable/{fg}" />\n'
                  '</layer-list>\n')
        if name in SPLASH:
            target = res / f"drawable-v31/cg_splash_animated_{SPLASH[name]}.xml"
            if not target.is_file():
                raise SystemExit(f"Splash drawable is missing: {target}")
            write(target, splash(res / f"drawable/{background}.xml",
                                 VIOLET if suffix == "white" else "#FFFFFFFF"))


def mark(size: int, plane: str, circle: str | None = None) -> str:
    """A small picture: the plane, alone or on a round background."""
    # The traced plane spans 511 units around (500.5, 524) of the artwork.
    scale = size * (0.54 if circle else 0.78) / 511
    body = ""
    if circle:
        r = size / 2
        body = (f'    <path android:fillColor="{circle}" android:pathData="M0 {r:g}'
                f'a{r:g} {r:g} 0 1 0 {size} 0a{r:g} {r:g} 0 1 0 -{size} 0z"/>\n')
    body += (f'    <group android:translateX="{size / 2 - 500.5 * scale:.3f}"'
             f' android:translateY="{size / 2 - 524 * scale:.3f}"\n'
             f'        android:scaleX="{scale:.5f}" android:scaleY="{scale:.5f}">\n'
             f'        <path android:fillColor="{plane}" android:pathData="{PLANE}"/>\n'
             '    </group>\n')
    return vector(size, body)


def marks(root: Path) -> None:
    """Replace the small cherries: settings row, notification, QR code, device list."""
    res = root / MAIN / "res-safegram/drawable"
    pictures = {
        "cg_settings": mark(24, "#FFFFFFFF"),
        "cg_settings_bra": mark(24, "#FFFFFFFF"),
        "cg_notification": mark(24, "#FFFFFFFF"),
        "cg_notification_bra": mark(24, "#FFFFFFFF"),
        "cg_logo_notch": mark(24, "#FFFFFFFF", VIOLET),
        "cg_logo_notch_white": mark(24, VIOLET, "#FFFFFFFF"),
        "avatar_cherry_bra": mark(56, "#FFFFFFFF", VIOLET),
    }
    for name, text in pictures.items():
        target = res / f"{name}.xml"
        if not target.is_file():
            raise SystemExit(f"Drawable is missing: {target}")
        write(target, text)

    # The settings row that opens SafeGram: violet instead of cherry pink.
    replace(root / MAIN / "java/com/safegram/client/preferences/helpers/TelegramSettingsHelper.kt",
            "0xFFE54C7F.toInt(), 0xFFA33156.toInt(),", "0xFF7030C4.toInt(), 0xFF3A166C.toInt(),")
    for locale, old, new in (("values", "SafeGram Preferences", "SafeGram Settings"),
                             ("values-ru", "SafeGram Preferences", "Настройки SafeGram")):
        replace(root / MAIN / f"res-safegram/{locale}/cg_strings.xml",
                f'<string name="CGP_AdvancedSettings">{old}</string>',
                f'<string name="CGP_AdvancedSettings">{new}</string>')


def code(root: Path) -> None:
    controller = root / UI / "LauncherIconController.java"
    text = controller.read_text(encoding="utf-8")
    for name, (suffix, background) in ICONS.items():
        fg = "safegram_icon_foreground_violet" if suffix == "white" else "safegram_icon_foreground"
        text, found = re.subn(
            rf'(?m)^(        {name}\("[A-Za-z_]+", )R\.(?:drawable|mipmap)\.\w+, R\.drawable\.\w+,',
            rf"\g<1>R.drawable.{background}, R.drawable.{fg},", text)
        if found != 1:
            raise SystemExit(f"Launcher icon entry not found: {name}")
    controller.write_text(text, encoding="utf-8")
    hidden = " || ".join(f"this == {name}" for name in HIDDEN)
    replace(controller,
            "        /** Cherrygram start */\n        public final int splashThemeLight;",
            "        public boolean safeGramHidden() {\n"
            f"            return {hidden};\n"
            "        }\n\n"
            "        /** Cherrygram start */\n        public final int splashThemeLight;")

    replace(root / MAIN / "java/com/safegram/client/preferences/AppIconsPreferencesEntry.java",
            "        return icons;\n    }\n\n    private void updateCarousel()",
            "        icons.removeIf(LauncherIcon::safeGramHidden);\n"
            "        return icons;\n    }\n\n    private void updateCarousel()")
    replace(root / UI / "Cells/AppIconsSelectorCell.java",
            "        availableIcons.addAll(Arrays.asList(LauncherIconController.LauncherIcon.values()));\n",
            "        availableIcons.addAll(Arrays.asList(LauncherIconController.LauncherIcon.values()));\n"
            "        availableIcons.removeIf(LauncherIconController.LauncherIcon::safeGramHidden);\n")

    # Upstream switches to the snow icon on its own every December, which would
    # replace the owner's approved icon on the home screen.
    replace(root / UI / "LaunchActivity.java",
            "        LauncherIconController.applySeasonalIconIfNeeded();\n", "")


def aliases(root: Path) -> None:
    """Give each launcher alias its own picture."""
    keys = {}
    controller = (root / UI / "LauncherIconController.java").read_text(encoding="utf-8")
    for name, (suffix, _) in ICONS.items():
        if suffix != "violet":
            keys[re.search(rf'(?m)^        {name}\("(\w+)"', controller).group(1)] = suffix
    changed = set()
    for manifest in (root / "TMessagesProj").rglob("AndroidManifest*.xml"):
        if "build" in manifest.parts:
            continue
        text = manifest.read_text(encoding="utf-8")
        for key, suffix in keys.items():
            text, found = re.subn(
                rf'(android:name="com\.safegram\.client\.{key}"[^>]*?android:icon=")@drawable/ic_safegram_launcher"',
                rf'\g<1>@drawable/ic_safegram_icon_{suffix}"', text)
            if found:
                changed.add(key)
        manifest.write_text(text, encoding="utf-8")
    if changed != set(keys):
        raise SystemExit(f"Launcher aliases without their own icon: {sorted(set(keys) - changed)}")


def about_screen(root: Path) -> None:
    """«О приложении»: the violet to black of the avatar behind the violet SafeGram icon."""
    preferences = root / MAIN / "java/com/safegram/client/preferences"
    header = preferences / "cells/AboutHeaderView.java"
    replace(header,
            "        private int filterColor;\n",
            "        private int filterColor;\n"
            "        private final Paint avatarPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.DITHER_FLAG);\n"
            "        private int avatarHeight;\n")
    original = (
        "            if (height != listView.getHeight()) {\n"
        "                height = listView.getHeight();\n"
        "                gradientPaint.setShader(new LinearGradient(0, 0, 0, height * 1.3f, LauncherIconTint.FADE_COLORS, LauncherIconTint.FADE_POSITIONS, Shader.TileMode.CLAMP));\n"
        "            }\n"
        "            if (filterColor != tint) {\n"
        "                filterColor = tint;\n"
        "                PorterDuffColorFilter filter = new PorterDuffColorFilter(tint, PorterDuff.Mode.SRC_IN);\n"
        "                gradientPaint.setColorFilter(filter);\n"
        "                glowPaint.setColorFilter(filter);\n"
        "            }\n"
        "            gradientPaint.setAlpha(140);\n"
        "            canvas.drawRect(0, 0, width, height, gradientPaint);\n")
    violet = (
        "            if (height != listView.getHeight()) {\n"
        "                height = listView.getHeight();\n"
        "                gradientPaint.setShader(new LinearGradient(0, 0, 0, height * 1.3f, LauncherIconTint.FADE_COLORS, LauncherIconTint.FADE_POSITIONS, Shader.TileMode.CLAMP));\n"
        "            }\n"
        "            if (filterColor != tint) {\n"
        "                filterColor = tint;\n"
        "                PorterDuffColorFilter filter = new PorterDuffColorFilter(tint, PorterDuff.Mode.SRC_IN);\n"
        "                gradientPaint.setColorFilter(filter);\n"
        "                glowPaint.setColorFilter(filter);\n"
        "            }\n"
        "            if (icon == LauncherIcon.CHERRY || icon == LauncherIcon.CHERRY_NY) {\n"
        "                if (avatarHeight != listView.getHeight()) {\n"
        "                    avatarHeight = listView.getHeight();\n"
        "                    avatarPaint.setShader(new LinearGradient(0, 0, width * 0.35f, avatarHeight,\n"
        "                            new int[]{0xFF552398, 0xFF3A166C, 0xFF210D3E, 0xFF0A0512},\n"
        "                            new float[]{0f, 0.28f, 0.58f, 1f}, Shader.TileMode.CLAMP));\n"
        "                }\n"
        "                canvas.drawRect(0, -listView.getHeight(), width, listView.getHeight() * 2, avatarPaint);\n"
        "            } else {\n"
        "                gradientPaint.setAlpha(140);\n"
        "                canvas.drawRect(0, 0, width, height, gradientPaint);\n"
        "            }\n")
    replace(header, original, violet)
    # The colour of the top fade and the status bar has to match the gradient.
    replace(preferences / "AboutPreferencesEntry.java",
            "            int tint = LauncherIconTint.getColor(LauncherIconController.getCurrentIcon());\n",
            "            if (LauncherIconController.getCurrentIcon() == LauncherIconController.LauncherIcon.CHERRY\n"
            "                    || LauncherIconController.getCurrentIcon() == LauncherIconController.LauncherIcon.CHERRY_NY) {\n"
            "                return 0xFF552398;\n"
            "            }\n"
            "            int tint = LauncherIconTint.getColor(LauncherIconController.getCurrentIcon());\n")


def accents(root: Path) -> None:
    """The remaining burgundy gradients of SafeGram's own rows become violet."""
    preferences = root / MAIN / "java/com/safegram/client/preferences"
    for name in ("CGPreferencesEntry.java", "AlternativeSupportScreen.java"):
        path = preferences / name
        text = path.read_text(encoding="utf-8")
        if "0xFFE54C7F, 0xFFA33156" not in text:
            raise RuntimeError(f"{name}: burgundy gradient not found")
        path.write_text(text.replace("0xFFE54C7F, 0xFFA33156", "0xFF7030C4, 0xFF3A166C"), encoding="utf-8")


def main() -> None:
    root = Path(sys.argv[1])
    resources(root)
    code(root)
    aliases(root)
    marks(root)
    about_screen(root)
    accents(root)
    print("SafeGram icons: colour variants, matching splash screens, no seasonal auto-switch.")


if __name__ == "__main__":
    main()
