#!/usr/bin/env python3
"""Deterministic SafeGram rebrand of the pinned Cherrygram-derived Android source.

Upstream copyright notices, ADDITIONAL_TERMS and required About attribution remain.
"""
import base64
import struct
from pathlib import Path
import re
import shutil
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: rebrand_safegram.py <upstream-checkout>")
root = Path(sys.argv[1]).resolve()
if not (root / "TMessagesProj").is_dir():
    raise SystemExit(f"Not an Android source checkout: {root}")

TEXT_SUFFIXES = {".java", ".kt", ".xml", ".gradle", ".kts", ".properties",
                 ".pro", ".txt", ".json", ".cfg", ".cmake", ".cpp", ".h", ".hpp"}
SKIP_PARTS = {".git", ".gradle", "build", "TMessagesProj_Modules",
              "third_party", "external", "node_modules"}
SKIP_NAMES = {"LICENSE", "ADDITIONAL_TERMS.md", "COPYING"}

def skipped(path):
    return any(part in SKIP_PARTS for part in path.parts) or path.name in SKIP_NAMES

def split_notice(text):
    if text.startswith("/**") and "This is the source code of Cherrygram for Android." in text[:1200]:
        end = text.find("*/")
        if end >= 0:
            return text[:end + 2], text[end + 2:]
    return "", text

def transform_body(body):
    parts = re.split(r"(?m)(^.*(?:Cherrygram start|Cherrygram finish).*$)", body)
    out = []
    for part in parts:
        if re.fullmatch(r".*(?:Cherrygram start|Cherrygram finish).*(?:\r?\n)?", part):
            out.append(part)
            continue
        part = part.replace("APP_VERSION_NAME_CHERRY", "APP_VERSION_NAME_SAFEGRAM")
        part = part.replace("uz.unnarsx.cherrygram", "com.safegram.client")
        part = part.replace("Cherrygram", "SafeGram")
        part = part.replace("cherrygram", "safegram")
        part = part.replace("CHERRYGRAM", "SAFEGRAM")
        out.append(part)
    return "".join(out)

scan_roots = [root / "TMessagesProj", root / "TMessagesProj_App",
              root / "TMessagesProj_AppHuawei", root / "TMessagesProj_AppHockeyApp",
              root / "TMessagesProj_AppStandalone", root / "buildSrc"]
explicit_files = [root / "gradle.properties", root / "settings.gradle",
                  root / "TMessagesProj/build.gradle", root / "TMessagesProj_App/build.gradle",
                  root / "TMessagesProj_AppHuawei/build.gradle",
                  root / "TMessagesProj_AppStandalone/build.gradle"]
processed = 0

def transform_file(path):
    global processed
    if not path.is_file() or skipped(path) or path.suffix.lower() not in TEXT_SUFFIXES:
        return
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return
    header, body = split_notice(original)
    updated = header + transform_body(body)
    if updated != original:
        path.write_text(updated, encoding="utf-8")
    processed += 1

for base in scan_roots:
    if base.exists():
        for path in base.rglob("*"):
            transform_file(path)
for path in explicit_files:
    transform_file(path)

# Relocate the old package tree so its physical path matches the new namespace.
moves = [
    (root / "TMessagesProj/src/main/java/uz/unnarsx/cherrygram",
     root / "TMessagesProj/src/main/java/com/safegram/client"),
    (root / "TMessagesProj_App/src/main/java/uz/unnarsx/cherrygram",
     root / "TMessagesProj_App/src/main/java/com/safegram/client"),
]
for source, target in moves:
    if source.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise SystemExit(f"Package destination already exists: {target}")
        shutil.move(str(source), str(target))

old_res = root / "TMessagesProj/src/main/res-cherrygram"
new_res = root / "TMessagesProj/src/main/res-safegram"
if old_res.exists():
    if new_res.exists():
        raise SystemExit(f"Resource destination already exists: {new_res}")
    shutil.move(str(old_res), str(new_res))

# Rename source files whose full name carried the former product name.
for base in [root / "TMessagesProj", root / "TMessagesProj_App",
             root / "TMessagesProj_AppHuawei", root / "TMessagesProj_AppStandalone",
             root / "buildSrc"]:
    if not base.exists():
        continue
    for path in sorted(base.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if not path.exists() or skipped(path):
            continue
        new_name = path.name.replace("Cherrygram", "SafeGram").replace("cherrygram", "safegram")
        if new_name != path.name:
            path.rename(path.with_name(new_name))

# SafeGram-controlled links and IDs. Numeric upstream community IDs are deliberately
# cleared; the visible links use the real SafeGram Telegram handles instead.
constants = root / "TMessagesProj/src/main/java/com/safegram/client/misc/Constants.kt"
if not constants.exists():
    constants = next((p for p in root.rglob("Constants.kt") if "safegram" in str(p).lower()), None)
if not constants or not constants.exists():
    raise SystemExit("SafeGram Constants.kt not found")
text = constants.read_text(encoding="utf-8")
assignments = {
    "PACKAGE_NAME": '"com.safegram.app"',
    "UPDATE_APP_URL": '"https://github.com/safegram-official/SafeGram/releases/latest"',
    "CG_AUTHOR": '"SafeGram • новости: @safegram_news"',
    "CG_CHANNEL_USERNAME": '"safegram_news"',
    "CG_CHANNEL_URL": '"https://t.me/safegram_news"',
    "CG_APKS_CHANNEL_USERNAME": '"safegram_news"',
    "CG_APKS_CHANNEL_URL": '"https://t.me/safegram_news"',
    "CG_BETA_APKS_CHANNEL_USERNAME": '"safegram_news"',
    "CG_BETA_APKS_CHANNEL_URL": '"https://t.me/safegram_news"',
    "CG_CHAT_USERNAME": '"scam_beta"',
    "CG_CHAT_URL": '"https://t.me/scam_beta"',
    "CG_OFFTOPIC_CHAT_USERNAME": '"scam_beta"',
    "CG_WEB_SITE_URL": '"https://github.com/safegram-official/SafeGram"',
    "CG_PRIVACY_URL": '"https://github.com/safegram-official/SafeGram"',
    "CG_DONATIONS_AND_TERMS_URL": '"https://github.com/safegram-official/SafeGram"',
    "CG_CROWDIN_URL": '"https://github.com/safegram-official/SafeGram"',
    "CG_GITHUB_URL": '"https://github.com/safegram-official/SafeGram"',
    "TIKTOK_URL": '"https://t.me/safegram_news"',
}
for key, value in assignments.items():
    pattern = re.compile(rf"(?m)^(\s*(?:var|const val)\s+{re.escape(key)}\s*=\s*).*$")
    text, count = pattern.subn(lambda m: m.group(1) + value, text, count=1)
    if count != 1:
        raise SystemExit(f"Expected one Constants.kt assignment for {key}; found {count}")
for key in ("SafeGram_Owner", "SafeGram_Channel", "SafeGram_Support",
            "SafeGram_APKs", "SafeGram_Beta", "SafeGram_Archive"):
    pattern = re.compile(rf"(?m)^(\s*const val\s+{re.escape(key)}\s*=\s*).*$")
    text, count = pattern.subn(lambda m: m.group(1) + "0L", text, count=1)
    if count != 1:
        raise SystemExit(f"Expected one SafeGram ID for {key}; found {count}")
constants.write_text(text, encoding="utf-8")

# Package ID and code namespace are intentionally different. Keep Android
# account identity and rare filesystem fallback aligned with applicationId.
auth_xml = root / "TMessagesProj/src/main/res/xml/auth.xml"
if auth_xml.exists():
    data = auth_xml.read_text(encoding="utf-8")
    data = data.replace('android:accountType="com.safegram.client"',
                        'android:accountType="com.safegram.app"')
    auth_xml.write_text(data, encoding="utf-8")

app_loader = root / "TMessagesProj/src/main/java/org/telegram/messenger/ApplicationLoader.java"
if app_loader.exists():
    data = app_loader.read_text(encoding="utf-8")
    data = data.replace("/data/data/com.safegram.client/files",
                        "/data/data/com.safegram.app/files")
    app_loader.write_text(data, encoding="utf-8")


# Correct the hard-coded social row on the About page.
about = root / "TMessagesProj/src/main/java/com/safegram/client/preferences/AboutPreferencesEntry.java"
if about.exists():
    text = about.read_text(encoding="utf-8")
    text = text.replace('"TikTok", "@safegram_official"', '"Telegram", "@safegram_news"')
    text = text.replace('R.drawable.tiktok_logo_outline, "Telegram"', 'R.drawable.msg_channel_solar, "Telegram"')
    about.write_text(text, encoding="utf-8")

# SafeGram name in all translated strings; About retains mandatory Cherrygram attribution.
credit = ("SafeGram is a modified version based on Cherrygram and Telegram for Android. "
          "Original Cherrygram source: https://github.com/arsLan4k1390/Cherrygram.")
for base in [root / "TMessagesProj/src/main/res-safegram", root / "TMessagesProj/src/main/res"]:
    if not base.exists():
        continue
    for path in base.rglob("*.xml"):
        if skipped(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        text = re.sub(r'(<string\s+name="CG_AppName"[^>]*>).*?(</string>)',
                      r'\1SafeGram\2', text, flags=re.S)
        text = re.sub(r'(<string\s+name="CGP_AdvancedSettings"[^>]*>).*?(</string>)',
                      r'\1SafeGram Preferences\2', text, flags=re.S)
        text = re.sub(r'(<string\s+name="CGP_About_Credits"[^>]*>).*?(</string>)',
                      lambda m: m.group(1) + credit + m.group(2), text, flags=re.S)
        path.write_text(text, encoding="utf-8")

# Use a SafeGram launcher mark instead of Cherrygram's cherry artwork.
for base in [root / "TMessagesProj/src", root / "TMessagesProj/config",
             root / "TMessagesProj_App/src", root / "TMessagesProj_AppStandalone/src"]:
    if not base.exists():
        continue
    for path in base.rglob("*.xml"):
        if skipped(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        text = re.sub(r'@mipmap/icon_launcher_cherry[A-Za-z0-9_]*',
                      '@drawable/ic_safegram_launcher', text)
        text = text.replace(
            'android:name="firebase_analytics_collection_deactivated" android:value="false"',
            'android:name="firebase_analytics_collection_deactivated" android:value="true"'
        )
        text = text.replace(
            'android:name="google_analytics_adid_collection_enabled" android:value="true"',
            'android:name="google_analytics_adid_collection_enabled" android:value="false"'
        )
        # Never ship the upstream Google Maps key in a SafeGram build.
        text = text.replace("AIzaSyBd1yu9V_Z-ktNND67u1gF0zH6AjMDRVoM", "")
        path.write_text(text, encoding="utf-8")

# Owner-provided SafeGram brand assets. Purple is the default launcher image;
# blue and graphite are available as alternate icon choices. Never layer them.
branding = Path(__file__).resolve().parent.parent / "assets" / "branding"
res = root / "TMessagesProj/src/main/res"

brand_assets = (
    ("safegram-icon-purple.webp.b64", "ic_safegram_launcher_image.webp"),
    ("safegram-icon-blue.webp.b64", "ic_safegram_brand_blue.webp"),
    ("safegram-icon-graphite.webp.b64", "ic_safegram_brand_graphite.webp"),
)
brand_output = res / "drawable-nodpi"
brand_output.mkdir(parents=True, exist_ok=True)
for source_name, target_name in brand_assets:
    source_path = branding / source_name
    if not source_path.is_file():
        raise SystemExit(f"Required owner-provided branding asset is missing: {source_path}")
    try:
        encoded = source_path.read_text(encoding="ascii").strip()
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Could not decode branding asset {source_path}: {exc}")
    if (len(payload) < 16 or payload[:4] != b"RIFF" or payload[8:12] != b"WEBP"
            or struct.unpack("<I", payload[4:8])[0] != len(payload) - 8):
        raise SystemExit(f"Invalid or truncated WebP branding asset: {source_path}")
    (brand_output / target_name).write_bytes(payload)

# Pre-Android 8: render the exact owner-provided square image.
legacy = res / "drawable/ic_safegram_launcher.xml"
legacy.parent.mkdir(parents=True, exist_ok=True)
legacy.write_text("""<?xml version="1.0" encoding="utf-8"?>
<bitmap xmlns:android="http://schemas.android.com/apk/res/android"
    android:src="@drawable/ic_safegram_launcher_image" />
""", encoding="utf-8")

# Android 8+: use the same complete image as a single foreground layer.
# The transparent background prevents the plane/background from being drawn twice.
adaptive = res / "drawable-anydpi-v26/ic_safegram_launcher.xml"
adaptive.parent.mkdir(parents=True, exist_ok=True)
adaptive.write_text("""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@android:color/transparent" />
    <foreground android:drawable="@drawable/ic_safegram_launcher_image" />
</adaptive-icon>
""", encoding="utf-8")

# Add alternate legacy/adaptive icon resources for the owner's blue and graphite variants.
def write_icon_variant(resource_name, image_name):
    legacy_icon = res / f'drawable/{resource_name}.xml'
    legacy_icon.parent.mkdir(parents=True, exist_ok=True)
    legacy_icon.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<bitmap xmlns:android="http://schemas.android.com/apk/res/android"\n'
        f'    android:src="@drawable/{image_name}" />\n',
        encoding="utf-8"
    )
    adaptive_icon = res / f'drawable-anydpi-v26/{resource_name}.xml'
    adaptive_icon.parent.mkdir(parents=True, exist_ok=True)
    adaptive_icon.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@android:color/transparent" />\n'
        f'    <foreground android:drawable="@drawable/{image_name}" />\n'
        '</adaptive-icon>\n',
        encoding="utf-8"
    )
    return legacy_icon, adaptive_icon

blue_legacy, blue_adaptive = write_icon_variant('ic_safegram_icon_blue', 'ic_safegram_brand_blue')
graphite_legacy, graphite_adaptive = write_icon_variant('ic_safegram_icon_graphite', 'ic_safegram_brand_graphite')

# Splash background colours sampled from the owner-provided images.
for colour_file, colour in (
    (res / 'values/colors.xml', '#5A3F80'),
    (res / 'values-night/colors.xml', '#1F0D3A'),
):
    colour_file.parent.mkdir(parents=True, exist_ok=True)
    if not colour_file.is_file():
        colour_file.write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n</resources>\n', encoding='utf-8')
    colour_text = colour_file.read_text(encoding='utf-8')
    if 'name="safegram_splash_background"' not in colour_text:
        colour_text = colour_text.replace('</resources>', f'    <color name="safegram_splash_background">{colour}</color>\n</resources>')
        colour_file.write_text(colour_text, encoding='utf-8')

splash_dir = root / 'TMessagesProj/src/main/res-safegram/values-v31'
splash_dir.mkdir(parents=True, exist_ok=True)
splash_styles = splash_dir / 'safegram_splash_styles.xml'
splash_styles.write_text('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="safegram_splash_background_light">#5A3F80</color>\n    <color name="safegram_splash_background_night">#1F0D3A</color>\n    <color name="safegram_splash_purple_light">#5A3F80</color>
    <color name="safegram_splash_purple_night">#1F0D3A</color>
    <color name="safegram_splash_blue_light">#54AAF0</color>
    <color name="safegram_splash_blue_night">#164A70</color>
    <color name="safegram_splash_graphite_light">#4B4A53</color>
    <color name="safegram_splash_graphite_night">#1D1D22</color>
    <style name="Theme.SafeGram.Splash.Purple.Light" parent="Theme.CG.Splash.Base.Light">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_purple_light</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_launcher_image</item>
    </style>
    <style name="Theme.SafeGram.Splash.Purple.Night" parent="Theme.CG.Splash.Base.Night">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_purple_night</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_launcher_image</item>
    </style>
    <style name="Theme.SafeGram.Splash.Blue.Light" parent="Theme.CG.Splash.Base.Light">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_blue_light</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_brand_blue</item>
    </style>
    <style name="Theme.SafeGram.Splash.Blue.Night" parent="Theme.CG.Splash.Base.Night">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_blue_night</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_brand_blue</item>
    </style>
    <style name="Theme.SafeGram.Splash.Graphite.Light" parent="Theme.CG.Splash.Base.Light">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_graphite_light</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_brand_graphite</item>
    </style>
    <style name="Theme.SafeGram.Splash.Graphite.Night" parent="Theme.CG.Splash.Base.Night">
        <item name="android:windowSplashScreenBackground">@color/safegram_splash_graphite_night</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/ic_safegram_brand_graphite</item>
    </style>
</resources>
''', encoding='utf-8')

# Replace upstream Cherrygram splash artwork in generic and optional splash resources.
for style_file in (
    res / 'values/styles.xml',
    res / 'values-night/styles.xml',
    res / 'values-v31/styles.xml',
    res / 'values-night-v31/styles.xml',
    root / 'TMessagesProj/src/main/res-safegram/values-v31/cg_splash_styles.xml',
    root / 'TMessagesProj/src/main/res-safegram/values-night-v31/styles.xml',
):
    if not style_file.is_file():
        continue
    style_text = style_file.read_text(encoding='utf-8')
    style_text = style_text.replace('@drawable/cg_splash_animated', '@drawable/ic_safegram_launcher_image')
    style_text = style_text.replace('@drawable/cg_splash_static', '@color/safegram_splash_background')
    style_text = style_text.replace('@color/cg_splash_background', '@color/safegram_splash_background')
    style_text = style_text.replace('@color/cg_splash_navigation_bar', '@color/safegram_splash_background')
    style_file.write_text(style_text, encoding='utf-8')
# Reuse the upstream carousel/Apply screen, but expose only SafeGram-owned icons.
controller = root / 'TMessagesProj/src/main/java/org/telegram/ui/LauncherIconController.java'
if not controller.is_file():
    raise SystemExit('LauncherIconController.java is missing')
controller_text = controller.read_text(encoding='utf-8')
enum_start = controller_text.find('    public enum LauncherIcon {')
enum_fields = controller_text.find('        public final String key;', enum_start)
if enum_start < 0 or enum_fields < 0:
    raise SystemExit('Could not locate LauncherIcon enum safely')
new_enum = '''    public enum LauncherIcon {
        CHERRY("SafeGram_Icon_Purple", R.drawable.ic_safegram_launcher, 0,
                R.string.SafeGramIconPurple,
                R.style.Theme_SafeGram_Splash_Purple_Light,
                R.style.Theme_SafeGram_Splash_Purple_Night),
        SAFEGRAM_BLUE("SafeGram_Icon_Blue", R.drawable.ic_safegram_icon_blue, 0,
                R.string.SafeGramIconBlue,
                R.style.Theme_SafeGram_Splash_Blue_Light,
                R.style.Theme_SafeGram_Splash_Blue_Night),
        SAFEGRAM_GRAPHITE("SafeGram_Icon_Graphite", R.drawable.ic_safegram_icon_graphite, 0,
                R.string.SafeGramIconGraphite,
                R.style.Theme_SafeGram_Splash_Graphite_Light,
                R.style.Theme_SafeGram_Splash_Graphite_Night);

'''
controller_text = controller_text[:enum_start] + new_enum + controller_text[enum_fields:]
seasonal_start = controller_text.find('    public static void applySeasonalIconIfNeeded() {')
seasonal_end = controller_text.find('    public static LauncherIcon getCurrentIcon()', seasonal_start)
if seasonal_start < 0 or seasonal_end < 0:
    raise SystemExit('Could not locate seasonal icon method safely')
controller_text = controller_text[:seasonal_start] + '''    public static void applySeasonalIconIfNeeded() {
        // SafeGram always preserves the icon explicitly selected by the owner/user.
    }

''' + controller_text[seasonal_end:]
controller.write_text(controller_text, encoding='utf-8')

# The existing app-icon carousel returns LauncherIcon.values(); with the enum above
# this now presents exactly three SafeGram variants without upstream Cherrygram icons.

# Replace upstream launcher aliases with three SafeGram launcher components.
main_manifest = root / 'TMessagesProj/src/main/AndroidManifest.xml'
if not main_manifest.is_file():
    raise SystemExit('Main AndroidManifest.xml is missing')
manifest_text = main_manifest.read_text(encoding='utf-8')
alias_pattern = re.compile(r'<activity-alias\b.*?</activity-alias>', re.S)
def keep_non_launcher_alias(match):
    block = match.group(0)
    name = re.search(r'android:name="([^"]+)"', block)
    if name and ('CG_Icon_' in name.group(1) or 'SafeGram_Icon_' in name.group(1)):
        return ''
    return block
manifest_text = alias_pattern.sub(keep_non_launcher_alias, manifest_text)
new_aliases = '''
        <activity-alias android:enabled="true"
            android:name="com.safegram.client.SafeGram_Icon_Purple"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@drawable/ic_safegram_launcher"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>
        <activity-alias android:enabled="false"
            android:name="com.safegram.client.SafeGram_Icon_Blue"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@drawable/ic_safegram_icon_blue"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>
        <activity-alias android:enabled="false"
            android:name="com.safegram.client.SafeGram_Icon_Graphite"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@drawable/ic_safegram_icon_graphite"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>
'''
if manifest_text.count('</application>') != 1:
    raise SystemExit('Expected one application closing tag in main manifest')
manifest_text = manifest_text.replace('</application>', new_aliases + '\n    </application>', 1)
main_manifest.write_text(manifest_text, encoding='utf-8')

# Localized names for the existing icon carousel.
icon_labels = {
    'SafeGramIconPurple': ('SafeGram • Фиолетовая', 'SafeGram • Purple'),
    'SafeGramIconBlue': ('SafeGram • Синяя', 'SafeGram • Blue'),
    'SafeGramIconGraphite': ('SafeGram • Графитовая', 'SafeGram • Graphite'),
}
for relative, label_index in (
    ('TMessagesProj/src/main/res/values/strings.xml', 1),
    ('TMessagesProj/src/main/res/values-ru/strings.xml', 0),
):
    strings_path = root / relative
    if not strings_path.is_file():
        raise SystemExit(f'Required strings file is missing: {relative}')
    strings_text = strings_path.read_text(encoding='utf-8')
    entries = []
    for key, labels in icon_labels.items():
        if f'name="{key}"' not in strings_text:
            entries.append(f'    <string name="{key}">{labels[label_index]}</string>')
    if entries:
        strings_text = strings_text.replace('</resources>', '\n'.join(entries) + '\n</resources>')
        strings_path.write_text(strings_text, encoding='utf-8')
# Keep the icon chooser limited to the three SafeGram-owned variants.
icon_picker = root / 'TMessagesProj/src/main/java/com/safegram/client/preferences/AppIconsPreferencesEntry.java'
if not icon_picker.is_file():
    raise SystemExit('AppIconsPreferencesEntry.java is missing')
picker_text = icon_picker.read_text(encoding='utf-8')
picker_pattern = re.compile(r'    private ArrayList<LauncherIcon> getAvailableIcons\(\) \{.*?^    \}', re.S | re.M)
picker_text, picker_count = picker_pattern.subn('''    private ArrayList<LauncherIcon> getAvailableIcons() {
        return new ArrayList<>(Arrays.asList(LauncherIcon.values()));
    }''', picker_text, count=1)
if picker_count != 1:
    raise SystemExit('Could not safely update the SafeGram icon picker list')
icon_picker.write_text(picker_text, encoding='utf-8')
# Point every app flavor's launcher and round icon at the same SafeGram asset.
def set_application_icon_attribute(manifest_path, attribute, value):
    data = manifest_path.read_text(encoding="utf-8")
    match = re.search(r"<application\b[^>]*>", data, flags=re.S)
    if not match:
        return
    tag = match.group(0)
    attr = re.compile(rf'(\bandroid:{attribute}\s*=\s*")[^"]*(")')
    if attr.search(tag):
        tag = attr.sub(rf'\1{value}\2', tag, count=1)
    else:
        tag = tag[:-1] + f' android:{attribute}="{value}">'
    data = data[:match.start()] + tag + data[match.end():]
    manifest_path.write_text(data, encoding="utf-8")

manifest_roots = [
    root / "TMessagesProj",
    root / "TMessagesProj_App",
    root / "TMessagesProj_AppHuawei",
    root / "TMessagesProj_AppHockeyApp",
    root / "TMessagesProj_AppStandalone",
]
manifest_count = 0
for base in manifest_roots:
    if not base.exists():
        continue
    for manifest in base.rglob("AndroidManifest*.xml"):
        if skipped(manifest):
            continue
        set_application_icon_attribute(manifest, "icon", "@drawable/ic_safegram_launcher")
        set_application_icon_attribute(manifest, "roundIcon", "@drawable/ic_safegram_launcher")
        manifest_count += 1

# Replace all upstream Cherrygram launcher references and splash artwork references.
for base in manifest_roots:
    if not base.exists():
        continue
    for path in base.rglob("*.xml"):
        if skipped(path):
            continue
        try:
            data = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        data = re.sub(r"@mipmap/icon_launcher_cherry[A-Za-z0-9_]*",
                      "@drawable/ic_safegram_launcher", data)
        data = re.sub(
            r'(<item\s+name="android:windowSplashScreenAnimatedIcon"\s*>).*?(</item>)',
            r"\1@drawable/ic_safegram_launcher_image\2", data, flags=re.S
        )
        data = re.sub(
            r'(<item\s+name="android:windowSplashScreenBrandingImage"\s*>).*?(</item>)',
            r"\1@drawable/ic_safegram_launcher_image\2", data, flags=re.S
        )
        path.write_text(data, encoding="utf-8")

# Replace old launcher resource references in Java/Kotlin as well as XML.
for base in manifest_roots:
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file() or skipped(path) or path.suffix.lower() not in {".xml", ".java", ".kt"}:
            continue
        try:
            data = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        data = re.sub(r"R[.]mipmap[.]icon_launcher_cherry[A-Za-z0-9_]*",
                      "R.drawable.ic_safegram_launcher", data)
        data = re.sub(r"@mipmap/icon_launcher_cherry[A-Za-z0-9_]*",
                      "@drawable/ic_safegram_launcher", data)
        path.write_text(data, encoding="utf-8")

# Fail fast if an app manifest still points at an upstream or inconsistent icon.
for base in manifest_roots:
    if not base.exists():
        continue
    for manifest in base.rglob("AndroidManifest*.xml"):
        if skipped(manifest):
            continue
        data = manifest.read_text(encoding="utf-8")
        app = re.search(r"<application\b[^>]*>", data, flags=re.S)
        if app:
            tag = app.group(0)
            for attr in ("icon", "roundIcon"):
                value = re.search(rf'\bandroid:{attr}\s*=\s*"([^"]+)"', tag)
                if not value or value.group(1) != "@drawable/ic_safegram_launcher":
                    raise SystemExit(f"Wrong android:{attr} in {manifest}")
if not (brand_output / "ic_safegram_launcher_image.webp").is_file():
    raise SystemExit("SafeGram launcher image was not generated")
if not (res / "drawable/ic_safegram_launcher.xml").is_file():
    raise SystemExit("Legacy SafeGram launcher resource was not generated")
if not adaptive.is_file():
    raise SystemExit("Adaptive SafeGram launcher resource was not generated")

# No app source or manifest may retain a Cherrygram launcher reference.
for base in manifest_roots:
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file() or skipped(path) or path.suffix.lower() not in {".xml", ".java", ".kt"}:
            continue
        try:
            data = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "icon_launcher_cherry" in data:
            raise SystemExit(f"Upstream launcher icon reference remains: {path}")

# Final owner-icon integration checks: no generated build may silently fall back to Cherrygram.
for required in (
    brand_output / 'ic_safegram_launcher_image.webp',
    brand_output / 'ic_safegram_brand_blue.webp',
    brand_output / 'ic_safegram_brand_graphite.webp',
    res / 'drawable/ic_safegram_launcher.xml',
    res / 'drawable/ic_safegram_icon_blue.xml',
    res / 'drawable/ic_safegram_icon_graphite.xml',
    res / 'drawable-anydpi-v26/ic_safegram_launcher.xml',
    res / 'drawable-anydpi-v26/ic_safegram_icon_blue.xml',
    res / 'drawable-anydpi-v26/ic_safegram_icon_graphite.xml',
    splash_styles,
):
    if not required.is_file():
        raise SystemExit(f'Required SafeGram owner icon resource is missing: {required}')
controller_check = controller.read_text(encoding='utf-8')
for required_name in ('SafeGram_Icon_Purple', 'SafeGram_Icon_Blue', 'SafeGram_Icon_Graphite'):
    if required_name not in controller_check:
        raise SystemExit(f'LauncherIconController is missing {required_name}')
if 'CHERRY_NY' in controller_check or 'DARK_CHERRY' in controller_check:
    raise SystemExit('Upstream Cherrygram icon variants remain in LauncherIconController')
picker_check = icon_picker.read_text(encoding='utf-8')
if 'LauncherIcon.values()' not in picker_check or 'EnumSet.of(' in picker_check:
    raise SystemExit('Icon picker still filters against the old Cherrygram enum')
manifest_check = main_manifest.read_text(encoding='utf-8')
for alias_name, expected_enabled in (
    ('SafeGram_Icon_Purple', 'true'),
    ('SafeGram_Icon_Blue', 'false'),
    ('SafeGram_Icon_Graphite', 'false'),
):
    blocks = [m.group(0) for m in alias_pattern.finditer(manifest_check) if alias_name in m.group(0)]
    if len(blocks) != 1:
        raise SystemExit(f'Main manifest must declare exactly one {alias_name} activity alias')
    enabled = re.search(r'android:enabled="(true|false)"', blocks[0])
    if not enabled or enabled.group(1) != expected_enabled:
        raise SystemExit(f'{alias_name} has an unexpected enabled state')
if 'CG_Icon_' in manifest_check or 'icon_launcher_cherry' in manifest_check:
    raise SystemExit('Cherrygram launcher aliases or icon references remain in main manifest')
splash_check = splash_styles.read_text(encoding='utf-8')
for required_name in (
    'Theme.SafeGram.Splash.Purple.Light',
    'Theme.SafeGram.Splash.Blue.Light',
    'Theme.SafeGram.Splash.Graphite.Light',
    'safegram_splash_background_light',
    'safegram_splash_background_night',
):
    if required_name not in splash_check:
        raise SystemExit(f'SafeGram Splash resource is missing: {required_name}')
# The debug APK must not require the upstream private release keystore.
app_gradle = root / "TMessagesProj_App/build.gradle"
if app_gradle.exists():
    text = app_gradle.read_text(encoding="utf-8")
    if "buildTypes {" in text:
        before, tail = text.split("buildTypes {", 1)
        if "debug {" in tail:
            pre, debug_tail = tail.split("debug {", 1)
            block, rest = debug_tail.split("\n        }", 1)
            block = re.sub(r"(?m)^\s*signingConfig\s+signingConfigs\.release\s*$", "", block)
            tail = pre + "debug {" + block + "\n        }" + rest
        text = before + "buildTypes {" + tail
    text = text.replace("def desktopPath", 'def desktopPath = "$' + '{projectDir}/build/output"')
    app_gradle.write_text(text, encoding="utf-8")

# Pin SafeGram 3.0 Beta 3 build identity.
props = root / "gradle.properties"
if props.exists():
    text = props.read_text(encoding="utf-8")
    def set_prop(data, key, value):
        pattern = re.compile(rf"(?m)^{re.escape(key)}=.*$")
        if pattern.search(data):
            return pattern.sub(f"{key}={value}", data, count=1)
        return data.rstrip() + f"\n{key}={value}\n"
    text = set_prop(text, "APP_VERSION_CODE", "30")
    text = set_prop(text, "APP_VERSION_NAME", "3.0-beta.3")
    text = set_prop(text, "APP_VERSION_NAME_SAFEGRAM", "3.0-beta.3")
    text = set_prop(text, "APP_PACKAGE", "com.safegram.app")
    props.write_text(text, encoding="utf-8")

# Disable analytics and remote controls until SafeGram owns its own back end.
analytics = root / "TMessagesProj/src/main/java/com/safegram/client/core/firebase/FirebaseAnalyticsHelper.kt"
if analytics.exists():
    text = analytics.read_text(encoding="utf-8")
    start = text.index("    fun init(context: Context) {")
    end = text.index("    fun onPrivacyConfigChanged", start)
    text = text[:start] + (
        "    fun init(context: Context) {\n"
        "        // SafeGram does not initialize third-party analytics.\n"
        "        firebaseAnalytics = null\n"
        "    }\n\n"
    ) + text[end:]
    text = text.replace(
        "firebaseAnalytics?.setAnalyticsCollectionEnabled(isEnabled)",
        "firebaseAnalytics = null"
    )
    analytics.write_text(text, encoding="utf-8")

crashlytics = root / "TMessagesProj/src/main/java/com/safegram/client/core/firebase/crashlytics/FirebaseCrashlyticsHelper.kt"
if crashlytics.exists():
    notice, body = split_notice(crashlytics.read_text(encoding="utf-8"))
    crashlytics.write_text(
        notice + (
            "package com.safegram.client.core.firebase.crashlytics\n\n"
            "object FirebaseCrashlyticsHelper {\n"
            "    fun updateUser(user: org.telegram.tgnet.TLRPC.User?) = Unit\n"
            "    fun logAsNonFatal(error: Throwable) = Unit\n"
            "}\n"
        ),
        encoding="utf-8"
    )

firebase_config = root / "TMessagesProj/src/main/java/com/safegram/client/core/configs/SafeGramFirebaseConfig.kt"
if firebase_config.exists():
    text = firebase_config.read_text(encoding="utf-8")
    start = text.index("    fun init() {")
    text = text[:start] + (
        "    fun init() {\n"
        "        // Firebase, remote telemetry and upstream remote controls are disabled in SafeGram.\n"
        "    }\n\n"
        "}\n"
    )
    for pref in (
        "CG_AllowSafeStarsUI1", "CG_AllowSafeSurfUI", "CG_AllowSafePayUI",
        "CG_AllowEdify", "CG_ShowAdsScreenInSettings",
        "CG_ShowAdsInPlayStoreBuilds", "CG_Allow_CommandsListener"
    ):
        text = text.replace(
            f'sharedPreferences.boolean("{pref}", true)',
            f'sharedPreferences.boolean("{pref}", false)'
        )
    firebase_config.write_text(text, encoding="utf-8")

remote = root / "TMessagesProj/src/main/java/com/safegram/client/core/firebase/remoteConfig/RemoteConfigHelper.kt"
if remote.exists():
    text = remote.read_text(encoding="utf-8")
    text, count = re.subn(r"private val REMOTE_URLS = listOf\(.*?^\s*\)",
                          "private val REMOTE_URLS = emptyList<String>()",
                          text, count=1, flags=re.S | re.M)
    if count != 1:
        raise SystemExit("Could not disable the upstream remote-config URL list safely")
    for key in ("show_ads_randomly", "show_ads_screen_in_settings",
                "show_ads_in_play_store_builds", "always_show_adsgram_in_chats",
                "allow_commands_listener", "allow_use_safestars", "allow_use_safesurf",
                "allow_use_safepay", "allow_use_edify"):
        text = text.replace(f"RemoteConfigConstants.{key} to true",
                            f"RemoteConfigConstants.{key} to false")
    remote.write_text(text, encoding="utf-8")

core_config = root / "TMessagesProj/src/main/java/com/safegram/client/core/configs/SafeGramCoreConfig.kt"
if core_config.exists():
    text = core_config.read_text(encoding="utf-8")
    text = re.sub(
        r"(?m)^\s*DonatesManager\.startAutoRefresh\(ApplicationLoader\.applicationContext, force = false, fromIntegrityChecker = false\)\s*$",
        "        // SafeGram remote donation refresh is disabled until an owned service exists.",
        text
    )
    core_config.write_text(text, encoding="utf-8")

# Final textual checks: old namespace is forbidden; Cherrygram can remain only in
# source notices and the About attribution string required by ADDITIONAL_TERMS.
stale_package, stale_ui = [], []
for base in [root / "TMessagesProj/src", root / "TMessagesProj/config",
             root / "TMessagesProj_App/src", root / "buildSrc/src"]:
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file() or skipped(path) or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "uz.unnarsx.cherrygram" in text:
            stale_package.append(str(path.relative_to(root)))
        body = split_notice(text)[1]
        if re.search(r'<string[^>]*>[^<]*Cherrygram[^<]*</string>', body, flags=re.I):
            if "CGP_About_Credits" not in text:
                stale_ui.append(str(path.relative_to(root)))

if stale_package:
    raise SystemExit("Old package imports remain:\n" + "\n".join(stale_package[:30]))
if stale_ui:
    raise SystemExit("Unrebranded user-visible strings remain:\n" + "\n".join(stale_ui[:30]))
# Fail the audit if any startup path can initialize Firebase, Crashlytics or analytics.
for base in (root / "TMessagesProj/src", root / "TMessagesProj_App/src"):
    if not base.exists():
        continue
    for source in base.rglob("*"):
        if not source.is_file() or source.suffix.lower() not in {".java", ".kt"}:
            continue
        data = source.read_text(encoding="utf-8")
        for forbidden in ("FirebaseAnalytics.getInstance(",
                          "FirebaseCrashlytics.getInstance()", "Firebase.analytics"):
            if forbidden in data:
                raise SystemExit(f"Third-party Firebase telemetry remains: {source}: {forbidden}")
        # Telegram's FCM push-token provider may initialize Firebase Core. It catches
        # missing-config failures; analytics and Crashlytics are separately disabled.
        if "FirebaseApp.initializeApp(" in data and source.name != "PushListenerController.java":
            raise SystemExit(f"Unexpected Firebase Core initialization: {source}")
for manifest in (root / "TMessagesProj/config").glob("AndroidManifest*.xml"):
    data = manifest.read_text(encoding="utf-8")
    if 'android:name="firebase_analytics_collection_deactivated" android:value="false"' in data:
        raise SystemExit(f"Firebase Analytics is not disabled in {manifest}")
    if 'android:name="google_analytics_adid_collection_enabled" android:value="true"' in data:
        raise SystemExit(f"Advertising ID collection is enabled in {manifest}")
# Reject upstream Google Maps credentials from the derivative source.
for base in (root / "TMessagesProj", root / "TMessagesProj_App"):
    if not base.exists():
        continue
    for source in base.rglob("*"):
        if not source.is_file() or skipped(source) or source.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            data = source.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if "AIzaSyBd1yu9V_Z-ktNND67u1gF0zH6AjMDRVoM" in data:
            raise SystemExit(f"Upstream Google Maps credential remains: {source}")
launcher_image = brand_output / "ic_safegram_launcher_image.webp"
if manifest_count == 0:
    raise SystemExit("No Android app manifests were found for launcher icon replacement")
if not launcher_image.is_file():
    raise SystemExit("Owner-provided SafeGram launcher image was not generated")
if not legacy.is_file():
    raise SystemExit("Legacy SafeGram launcher resource was not generated")
if not adaptive.is_file():
    raise SystemExit("Adaptive SafeGram launcher resource was not generated")
print(f"SafeGram source rebrand completed. Text files checked: {processed}.")
print(f"Launcher icon applied to {manifest_count} Android manifests.")
print("Legal notices preserved; app namespace, identity, links and launcher artwork rebranded.")
