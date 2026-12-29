#!/usr/bin/env python3
"""SafeGram's own developer and supporter badges.

Upstream badges belong to the Cherrygram author and his donors. They are replaced
with two SafeGram images, shown to the ids from the badge server (assets/badges_url.txt), or assets/badges.txt.

Usage: fix_badges.py <prepared-upstream-directory>
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA = "TMessagesProj/src/main/java"
CLIENT = f"{JAVA}/com/safegram/client"
UI = f"{JAVA}/org/telegram/ui"
RES = "TMessagesProj/src/main/res-safegram"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"{path}: expected one match, found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_between(path: Path, start: str, end: str, new: str) -> None:
    """Replaces from start (included) to end (excluded)."""
    text = path.read_text(encoding="utf-8")
    pattern = re.escape(start) + r".*?(?=" + re.escape(end) + ")"
    text, found = re.subn(pattern, lambda _: new, text, flags=re.S)
    if found != 1:
        raise SystemExit(f"{path}: expected one block, found {found}: {start[:80]!r}")
    path.write_text(text, encoding="utf-8")


def read_badges() -> dict[str, list[int]]:
    badges: dict[str, list[int]] = {"developer": [], "supporter": []}
    for number, line in enumerate((ROOT / "assets/badges.txt").read_text(encoding="utf-8").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"(developer|supporter)\s+([1-9][0-9]{0,17})", line)
        if not match:
            raise SystemExit(f"assets/badges.txt line {number}: expected 'developer <id>' or 'supporter <id>'")
        badges[match[1]].append(int(match[2]))
    return badges


def read_url() -> str:
    lines = (ROOT / "assets/badges_url.txt").read_text(encoding="utf-8").splitlines()
    urls = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    if not urls:
        return ""
    if len(urls) != 1 or not re.fullmatch(r"https://[A-Za-z0-9.-]+/badges\.txt", urls[0]):
        raise SystemExit("assets/badges_url.txt: expected one https://<host>/badges.txt line")
    return urls[0]


def main() -> None:
    root = Path(sys.argv[1])
    badges = read_badges()

    java = (ROOT / "overlay/SafeGramBadges.java.in").read_text(encoding="utf-8")
    for kind in badges:
        java = java.replace(f"@{kind.upper()}S@", ", ".join(f"{i}L" for i in badges[kind]))
    java = java.replace("@URL@", read_url())
    (root / CLIENT / "donates/SafeGramBadges.java").write_text(java, encoding="utf-8")

    drawables = root / RES / "drawable-nodpi"
    drawables.mkdir(parents=True, exist_ok=True)
    for kind in badges:
        shutil.copyfile(ROOT / f"assets/branding/badge_{kind}.png", drawables / f"safegram_badge_{kind}.png")

    strings = {
        "values": ("%1$s is the SafeGram creator", "%1$s supported SafeGram"),
        "values-ru": ("%1$s — создатель SafeGram", "%1$s поддерживает SafeGram"),
    }
    for folder, (developer, supporter) in strings.items():
        replace_once(root / RES / folder / "cg_strings.xml", "</resources>",
                     f'    <string name="SG_BadgeDeveloper">{developer}</string>\n'
                     f'    <string name="SG_BadgeSupporter">{supporter}</string>\n</resources>')

    # Who gets a badge.
    helper = root / CLIENT / "donates/BadgeHelper.kt"
    replace_between(helper, "        fun getSafeGramStatusId(user: TLRPC.User?): Long {", "        @JvmStatic\n",
                    "        fun getSafeGramStatusId(user: TLRPC.User?): Long {\n"
                    "            return if (user == null) 0L else SafeGramBadges.badgeFor(user.id)\n"
                    "        }\n\n")
    replace_between(helper, "        fun hasSafeGramStatusParticles(user: TLRPC.User?): Boolean {", "        @JvmStatic\n",
                    "        fun hasSafeGramStatusParticles(user: TLRPC.User?): Boolean {\n"
                    "            return false\n"
                    "        }\n\n")

    # One place turns a badge id into its picture for every screen.
    replace_once(root / UI / "Components/AnimatedEmojiDrawable.java",
                 "        public boolean set(long documentId, int cacheType, boolean animated) {\n",
                 "        public boolean set(long documentId, int cacheType, boolean animated) {\n"
                 "            if (com.safegram.client.donates.SafeGramBadges.isBadge(documentId)) {\n"
                 "                if (com.safegram.client.donates.SafeGramBadges.isDrawableFor(drawables[0], documentId)) {\n"
                 "                    return false;\n"
                 "                }\n"
                 "                set(com.safegram.client.donates.SafeGramBadges.createDrawable(documentId), animated);\n"
                 "                return true;\n"
                 "            }\n")

    # Settings header had its own copy of the upstream rules.
    replace_between(root / UI / "SettingsActivity.java",
                    "            long emojiDocumentId;\n            boolean isCGPremium = false; // cgPremium\n",
                    "            if (emojiDocumentId != 0) {\n                safegramStatusDrawable.set(emojiDocumentId, false);",
                    "            final long emojiDocumentId = BadgeHelper.getSafeGramStatusId(user);\n"
                    "            final boolean showParticles = false;\n"
                    "            if (emojiDocumentId == 0) {\n"
                    "                textView.setRightDrawable2(null);\n"
                    "            }\n\n")

    # Taps explain the badge instead of advertising donations.
    replace_between(root / CLIENT / "helpers/ProfileActivityHelper.java",
                    "            nameTextView.setRightDrawable2OnClick(v -> {\n",
                    "        }\n    }\n\n    private void showDonatorHint(",
                    "            nameTextView.setRightDrawable2OnClick(v -> BulletinFactory.of(profileActivity)\n"
                    "                    .createSimpleBulletin(R.raw.contact_check, com.safegram.client.donates.SafeGramBadges\n"
                    "                            .describe(emojiDocumentId, UserObject.getUserName(user)))\n"
                    "                    .show());\n")
    replace_once(root / UI / "ChatActivity.java",
                 "            if (!TextUtils.isEmpty(giftSlug)) {\n"
                 "                Browser.openUrl(getContext(), \"https://\" + getMessagesController().linkPrefix + \"/nft/\" + giftSlug);\n",
                 "            final long safeGramBadge = user == null ? 0 : com.safegram.client.donates.SafeGramBadges.badgeFor(user.id);\n"
                 "            if (document == null && TextUtils.isEmpty(giftSlug) && safeGramBadge != 0) {\n"
                 "                BulletinFactory.of(ChatActivity.this).createSimpleBulletin(R.raw.contact_check,\n"
                 "                        com.safegram.client.donates.SafeGramBadges.describe(safeGramBadge, UserObject.getUserName(user))).show();\n"
                 "                return;\n"
                 "            }\n"
                 "            if (!TextUtils.isEmpty(giftSlug)) {\n"
                 "                Browser.openUrl(getContext(), \"https://\" + getMessagesController().linkPrefix + \"/nft/\" + giftSlug);\n")

    total = sum(len(v) for v in badges.values())
    print(f"SafeGram badges installed ({total} people listed).")


if __name__ == "__main__":
    main()
