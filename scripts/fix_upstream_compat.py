#!/usr/bin/env python3
"""Make the pinned, partially cleaned Cherrygram snapshot compile as SafeGram.

The upstream snapshot contains call sites for optional fork-only UI classes whose
implementations were removed, plus several API mismatches. These compatibility
shims deliberately disable only those unavailable optional effects and keep the
standard Telegram UI paths available. Every source edit is guarded by exact-match
checks so upstream drift fails early instead of silently rewriting unrelated code.
"""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: fix_upstream_compat.py <upstream-checkout>")

root = Path(sys.argv[1]).resolve()

def file(rel: str) -> Path:
    p = root / rel
    if not p.is_file():
        raise SystemExit(f"Required source file is missing: {rel}")
    return p

def replace_once(rel: str, old: str, new: str) -> None:
    p = file(rel)
    data = p.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"{rel}: expected one exact match, found {count}: {old[:100]!r}")
    p.write_text(data.replace(old, new, 1), encoding="utf-8")

def insert_before_last_brace(rel: str, addition: str) -> None:
    p = file(rel)
    data = p.read_text(encoding="utf-8")
    pos = data.rfind("}")
    if pos < 0:
        raise SystemExit(f"{rel}: closing brace not found")
    p.write_text(data[:pos] + addition + data[pos:], encoding="utf-8")

# The upstream checkout has ChatActivity call sites for a newer message-menu API,
# while the matching helper implementation is an intentional no-op placeholder.
menu_helper = "TMessagesProj/src/main/java/com/safegram/client/chats/ui/MessageMenuHelper.java"
p = file(menu_helper)
data = p.read_text(encoding="utf-8")
if "public boolean openMenuByLongPress()" not in data:
    insert_before_last_brace(menu_helper, """
    // SafeGram compatibility: retain Telegram's standard context-menu behavior.
    public static final int LONG_PRESS_DURATION = android.view.ViewConfiguration.getLongPressTimeout();

    public boolean openMenuByLongPress() { return false; }
    public long getLongPressDuration() { return LONG_PRESS_DURATION; }
    public void activatePress(View view) { }
    public void releasePress(View view) { }
    public void setMessagePressed(View view, boolean pressed) { }
    public void applyPressScale(Canvas canvas, ChatMessageCell cell) { }
    public boolean onChatListTouchEvent(android.view.MotionEvent event) { return false; }
    public boolean takeChatListCancel() { return false; }
    public boolean checkMenuTextSelectionTap(android.view.MotionEvent event) { return false; }
    public static boolean useNativeBlur() { return false; }

    public void hideMessageView(
            View originalCell, ChatActivity chatActivity,
            ChatActivity.ChatActivityAdapter chatAdapter,
            Activity parentActivity, boolean hide
    ) {
        hideMessageView(originalCell, chatActivity, chatAdapter, null, parentActivity, hide, true);
    }

    public void hideMessageView(
            View originalCell, ChatActivity chatActivity,
            ChatActivity.ChatActivityAdapter chatAdapter,
            Activity parentActivity, boolean hide, boolean animated
    ) {
        hideMessageView(originalCell, chatActivity, chatAdapter, null, parentActivity, hide, animated);
    }

""")

# ChatActivity now supplies allowReplyDirectly as an extra menu flag; the old
# compact view remains a placeholder, so route it through the existing ctor.
compact = "TMessagesProj/src/main/java/com/safegram/client/chats/ui/MessageMenuCompactView.java"
p = file(compact)
data = p.read_text(encoding="utf-8")
if "boolean allowReplyDirectly" not in data:
    marker = "    public static boolean allowCompactStyle() {"
    overload = """    public MessageMenuCompactView(
            ChatActivity chatActivity, MessageObject messageObject, int optionsSize,
            boolean allowReply, boolean allowReplyDirectly, boolean allowEdit, boolean allowForward,
            boolean allowCopy, boolean allowCopyPhoto, boolean allowCopyLink, boolean allowDelete
    ) {
        this(chatActivity, messageObject, optionsSize, allowReply, allowEdit, allowForward,
                allowCopy, allowCopyPhoto, allowCopyLink, allowDelete);
    }

"""
    if data.count(marker) != 1:
        raise SystemExit(f"{compact}: expected one compact-style marker")
    p.write_text(data.replace(marker, overload + marker, 1), encoding="utf-8")

# The pinned source references the reaction-glass class, but that optional
# drawing implementation is absent from the source snapshot.
profile_dir = root / "TMessagesProj/src/main/java/com/safegram/client/profile"
menu_dir = root / "TMessagesProj/src/main/java/com/safegram/client/chats/ui"
profile_dir.mkdir(parents=True, exist_ok=True)
menu_dir.mkdir(parents=True, exist_ok=True)

def write_new(path: Path, source: str) -> None:
    if path.exists():
        raise SystemExit(f"Refusing to overwrite existing compatibility source: {path}")
    path.write_text(source, encoding="utf-8")

write_new(menu_dir / "MessageMenuReactionsGlass.java", """package com.safegram.client.chats.ui;

import android.graphics.Canvas;
import android.graphics.RectF;
import org.telegram.ui.ActionBar.Theme;

/** No-op fallback: the optional glass reaction renderer is not in the pinned source. */
public final class MessageMenuReactionsGlass {
    public MessageMenuReactionsGlass(Theme.ResourcesProvider resourcesProvider) { }
    public void draw(Canvas canvas, RectF bounds, float radius, int alpha, boolean isWindow) { }
}
""")

write_new(profile_dir / "CGProfileAvatarEffectsLayout.java", """package com.safegram.client.profile;

import android.content.Context;
import android.graphics.Canvas;
import android.view.MotionEvent;
import android.view.View;
import android.widget.FrameLayout;
/** Safe fallback for the removed optional Cherrygram profile-effect container. */
public class CGProfileAvatarEffectsLayout extends FrameLayout {
    public interface MusicPlayingListener {
        void onMusicPlaying(boolean playing);
    }

    public CGProfileAvatarEffectsLayout(Context context) {
        super(context);
    }

    public void setGiftsView(int currentAccount, CGProfileGiftsView giftsView,
            View avatarGooey, View avatarContainer, View storyView, View topView,
            MusicPlayingListener onMusicPlaying) {
        // Standard Telegram profile children are still attached by ProfileActivity.
    }

    public void applyPatternPulse(Canvas canvas, Object drawingOwner) { }

    public boolean dispatchGiftTouch(MotionEvent event) { return false; }

    public void setStoryRingDim(float dim) { }
}
""")

write_new(profile_dir / "CGProfileGiftsView.java", """package com.safegram.client.profile;

import android.content.Context;
import android.view.View;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.ProfileActivity;
import org.telegram.ui.Stars.ProfileGiftsView;

/** Uses Telegram's native gift bubbles when the optional Cherrygram carousel is absent. */
public class CGProfileGiftsView extends ProfileGiftsView {
    public CGProfileGiftsView(Context context, int currentAccount, long dialogId,
            View avatarContainer, ProfileActivity.AvatarImageView avatarImage,
            Theme.ResourcesProvider resourcesProvider) {
        super(context, currentAccount, dialogId, avatarContainer, avatarImage, resourcesProvider);
    }

    public boolean isInCarouselZoneOnScreen(float x, float y) {
        return false;
    }
}
""")

write_new(profile_dir / "CGProfileMusicBeat.java", """package com.safegram.client.profile;

import java.nio.ByteBuffer;

/** No-op fallback for the optional profile-music beat visualizer. */
public final class CGProfileMusicBeat {
    public static final long DISPATCH_DELAY_MS = 0L;

    public void configure(int sampleRateHz, int channelCount, int encoding) { }
    public float consume(ByteBuffer buffer) { return -1f; }
    public static boolean hasListeners() { return false; }
    public static void dispatch(float beat) { }
}
""")

# The upstream folder helper no longer implements this optional offset hook.
folders = "TMessagesProj/src/main/java/com/safegram/client/core/ui/folders/FoldersHelper.kt"
p = file(folders)
data = p.read_text(encoding="utf-8")
if "fun getBulletinBottomOffset(" not in data:
    insert_before_last_brace(folders, """
    // Optional offset feature was removed upstream; keep the Telegram layout unchanged.
    fun getBulletinBottomOffset(dialogsActivity: DialogsActivity): Int = 0

""")

# The two listener calls survived after their controller methods were removed.
camera_view = "TMessagesProj/src/main/java/com/safegram/client/camera/CameraXView.java"
replace_once(
    camera_view,
    "        controller.setOnLensSwitchStarted(this::startLensSwitchAnimation);\n"
    "        controller.setOnLensSettled(this::onLensSwitchSettled);\n",
    ""
)

# Remove the optional camera zoom-slider fit block; the constants it depended on
# were removed upstream. The base sizing path remains active.
camera = "TMessagesProj/src/main/java/org/telegram/ui/Components/InstantCameraView2.java"
p = file(camera)
data = p.read_text(encoding="utf-8")
marker = "        if (isZoomSliderActive() && getMeasuredHeight() > 0) {"
if marker in data:
    start = data.index(marker)
    brace = data.index("{", start)
    depth = 1
    end = brace + 1
    while end < len(data) and depth:
        if data[end] == "{":
            depth += 1
        elif data[end] == "}":
            depth -= 1
        end += 1
    if depth != 0:
        raise SystemExit(f"{camera}: unterminated zoom-slider fit block")
    data = data[:start] + data[end:]
    p.write_text(data, encoding="utf-8")

# SafeGram's edited-history title uses the CharSequence overload of setTitle.
history = "TMessagesProj/src/main/java/org/telegram/messenger/EditedMessageHistoryController.java"
replace_once(
    history,
    ".setTitle(R.string.SG_EditHistoryTitle)",
    ".setTitle(org.telegram.messenger.LocaleController.getString(R.string.SG_EditHistoryTitle))"
)
replace_once(
    history,
    ".setPositiveButton(R.string.OK, null)",
    ".setPositiveButton(org.telegram.messenger.LocaleController.getString(R.string.OK), null)"
)

# Sanity checks on the compatibility sources and on the deliberately disabled paths.
for rel in [
    "TMessagesProj/src/main/java/com/safegram/client/chats/ui/MessageMenuReactionsGlass.java",
    "TMessagesProj/src/main/java/com/safegram/client/profile/CGProfileAvatarEffectsLayout.java",
    "TMessagesProj/src/main/java/com/safegram/client/profile/CGProfileGiftsView.java",
    "TMessagesProj/src/main/java/com/safegram/client/profile/CGProfileMusicBeat.java",
]:
    file(rel)

if "controller.setOnLensSwitchStarted" in file(camera_view).read_text(encoding="utf-8"):
    raise SystemExit("CameraXView still references removed lens-switch listener API")
if "CIRCLE_MIN_TOP_MARGIN_DP" in file(camera).read_text(encoding="utf-8"):
    raise SystemExit("InstantCameraView2 still references removed camera fit constants")
history_text = file(history).read_text(encoding="utf-8")
if ".setPositiveButton(R.string.OK, null)" in history_text:
    raise SystemExit("Edited message history still uses the incompatible integer button-title overload")

print("SafeGram upstream compatibility pass applied with exact-match checks.")

# SafeGram's own fixes run last, on the rebranded and compatible tree.
import subprocess

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("safegram_fixes.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_ios_menu.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_deleted_history.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_main_tabs.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_badges.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_ios_style.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_folders_and_dead_switches.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_ghost_mode.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("fix_beta3_list.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_extras.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_circled.py")), str(root)],
    check=True,
)
subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_videos.py")), str(root)],
    check=True,
)
subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_videos2.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_menu_video.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_support.py")), str(root)],
    check=True,
)

subprocess.run(
    [sys.executable, str(Path(__file__).with_name("implement_icons.py")), str(root)],
    check=True,
)
