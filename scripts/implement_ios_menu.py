#!/usr/bin/env python3
"""SafeGram's own iOS-style message menu.

The public Cherrygram source ships this feature as empty placeholders, so this
is an independent implementation on top of Telegram's standard popup:
blurred chat, reactions above the message, menu below it (the highlighted
message slides to make room) and, optionally, opening by long press.

Tablets, bubbles, an open keyboard, albums (unless «show the whole album» is
on) and messages too tall to fit keep the standard placement (still blurred).

Usage: implement_ios_menu.py <prepared-upstream-directory>
"""

from __future__ import annotations

import sys
from pathlib import Path

JAVA = "TMessagesProj/src/main/java"
HELPER = f"{JAVA}/com/safegram/client/chats/ui/MessageMenuHelper.java"
INJECTOR = f"{JAVA}/com/safegram/client/chats/CGMessageMenuInjector.kt"
CHAT = f"{JAVA}/org/telegram/ui/ChatActivity.java"
CONTAINER = f"{JAVA}/org/telegram/ui/Components/ChatScrimPopupContainerLayout.java"

HELPER_METHODS = '''    public boolean isIosStyle() {
        return Build.VERSION.SDK_INT >= Build.VERSION_CODES.R
                && !org.telegram.messenger.AndroidUtilities.isTablet()
                && com.safegram.client.core.configs.SafeGramMessagesConfig.INSTANCE.getBlurMessageMenuBackground();
    }

    public boolean openMenuByLongPress() {
        return isIosStyle()
                && com.safegram.client.core.configs.SafeGramMessagesConfig.INSTANCE.getMsgMenuOpenByLongPress();
    }

    /**
     * Opens a gap in the popup for the message (or album), so that reactions sit above it and the
     * menu below, and lifts the whole stack to the middle of the screen.
     * All bounds are window coordinates. Returns {popupY, how far the message has to move},
     * or null when it cannot fit; the popup is left untouched in that case.
     */
    public float[] arrangeAroundMessage(
            int messageTop, int height, ChatScrimPopupContainerLayout container, View reactions, View menu,
            int listTop, int listBottom, int screenTop, int screenBottom, boolean outgoing
    ) {
        if (menu.getParent() != container || container.getBottomView() != null) return null;

        final int gap = org.telegram.messenger.AndroidUtilities.dp(6);
        int above = gap;
        if (reactions != null && reactions.getParent() == container) {
            final LinearLayout.LayoutParams params = (LinearLayout.LayoutParams) reactions.getLayoutParams();
            above += params.topMargin + reactions.getMeasuredHeight() + params.bottomMargin;
        }

        final LinearLayout.LayoutParams menuParams = (LinearLayout.LayoutParams) menu.getLayoutParams();
        final int menuMargins = menuParams.topMargin + menuParams.bottomMargin;
        final int menuHeight = menu.getMeasuredHeight();
        final int room = screenBottom - screenTop - above - height - gap - menuMargins;
        final int shownMenu = Math.min(menuHeight, room);
        if (height <= 0 || shownMenu < Math.min(menuHeight, org.telegram.messenger.AndroidUtilities.dp(200))) {
            return null;
        }

        final int low = Math.max(listTop, screenTop + above);
        final int high = Math.min(listBottom - height, screenBottom - height - gap - menuMargins - shownMenu);
        if (low > high) return null;

        final int total = above + height + gap + menuMargins + shownMenu;
        final int centered = screenTop + (screenBottom - screenTop - total) / 2 + above;
        final int top = Math.max(low, Math.min(centered, high));

        if (shownMenu < menuHeight) menuParams.height = shownMenu; // the menu scrolls
        container.addView(new View(container.getContext()), container.indexOfChild(menu),
                new LinearLayout.LayoutParams(1, height + gap * 2));
        container.cgMenuOnRight = outgoing;
        container.setMaxHeight(screenBottom - screenTop);
        final int limit = View.MeasureSpec.makeMeasureSpec(
                org.telegram.messenger.AndroidUtilities.dp(1000), View.MeasureSpec.AT_MOST);
        container.measure(limit, limit);

        return new float[]{top - above, top - messageTop};
    }
'''

PLACEMENT = '''            float cgShift = 0;
            if (getMessageMenuHelper().isIosStyle() && v instanceof ChatMessageCell && !isInsideContainer
                    && !inBubbleMode && !isKeyboardVisible()) {
                final int[] cgLocation = new int[2];
                // The message alone, or the rectangle around every cell of its album.
                int cgTop = 0;
                int cgHeight = 0;
                final MessageObject.GroupedMessages cgGroup = getValidGroupedMessage(message);
                if (cgGroup == null) {
                    v.getLocationInWindow(cgLocation);
                    cgTop = cgLocation[1];
                    cgHeight = v.getHeight();
                } else if (com.safegram.client.core.configs.SafeGramMessagesConfig.INSTANCE.getMsgMenuShowWholeAlbum()) {
                    int cgMin = Integer.MAX_VALUE;
                    int cgMax = Integer.MIN_VALUE;
                    int cgFound = 0;
                    for (int cgIndex = 0; cgIndex < chatListView.getChildCount(); cgIndex++) {
                        final View cgChild = chatListView.getChildAt(cgIndex);
                        if (cgChild instanceof ChatMessageCell && ((ChatMessageCell) cgChild).getCurrentMessagesGroup() == ((ChatMessageCell) v).getCurrentMessagesGroup()) {
                            cgChild.getLocationInWindow(cgLocation);
                            cgMin = Math.min(cgMin, cgLocation[1]);
                            cgMax = Math.max(cgMax, cgLocation[1] + cgChild.getHeight());
                            cgFound++;
                        }
                    }
                    if (cgFound == cgGroup.messages.size()) {
                        cgTop = cgMin;
                        cgHeight = cgMax - cgMin;
                    }
                }
                chatListView.getLocationInWindow(cgLocation);
                final int cgListTop = (int) (cgLocation[1] + chatListViewPaddingTop - chatListViewPaddingVisibleOffset - dp(4));
                contentView.getLocationInWindow(cgLocation);
                final int cgBottom = cgLocation[1] + contentView.getHeight();
                final int cgListBottom = (int) (cgBottom - windowInsetsStateHolder.getCurrentMaxBottomInset()
                        - inputIslandHeightCurrent - getTopicTabsSideSize(TopicsTabsView.Position.BOTTOM) - dp(9));
                final float[] cgPlace = getMessageMenuHelper().arrangeAroundMessage(
                        cgTop, cgHeight, scrimPopupContainerLayout, reactionsLayout, popupLayout, cgListTop, cgListBottom,
                        AndroidUtilities.statusBarHeight + dp(4), cgBottom - AndroidUtilities.navigationBarHeight - dp(8),
                        message.isOutOwner());
                if (cgPlace != null) {
                    popupY = (int) cgPlace[0];
                    cgShift = cgPlace[1];
                    popupX = message.isOutOwner()
                            ? chatListView.getMeasuredWidth() - scrimPopupContainerLayout.getMeasuredWidth() - dp(6)
                            : dp(6);
                }
            }

'''


SHIFT_METHOD = '''    private float cgShiftFor(View child) {
        if (cgScrimShiftY == 0 || child == null) {
            return 0;
        }
        boolean moves = child == scrimView;
        if (!moves && scrimView instanceof ChatMessageCell && child instanceof ChatMessageCell) {
            final MessageObject.GroupedMessages group = ((ChatMessageCell) scrimView).getCurrentMessagesGroup();
            moves = group != null && group == ((ChatMessageCell) child).getCurrentMessagesGroup();
        }
        return moves ? cgScrimShiftY * scrimViewProgress : 0;
    }

'''


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: implement_ios_menu.py <prepared-upstream-directory>")
    root = Path(sys.argv[1])

    def replace_once(rel: str, old: str, new: str) -> None:
        path = root / rel
        data = path.read_text(encoding="utf-8")
        count = data.count(old)
        if count != 1:
            raise SystemExit(f"{rel}: expected one exact match, found {count}: {old[:100]!r}")
        path.write_text(data.replace(old, new, 1), encoding="utf-8")

    # own messages: hug the right edge (the translation fades out on swipe-back pages)
    replace_once(CONTAINER,
                 "        maxHeight = getMeasuredHeight();\n",
                 "        if (cgMenuOnRight && reactionsLayout != null && popupWindowLayout != null) {\n"
                 "            final View menu = popupWindowLayout.getSwipeBack() != null\n"
                 "                    ? popupWindowLayout.getSwipeBack().getChildAt(0) : popupWindowLayout.getChildAt(0);\n"
                 "            popupLayoutLeftOffset = Math.max(0, getMeasuredWidth() - menu.getMeasuredWidth() - dp(32));\n"
                 "            updatePopupTranslation();\n"
                 "        }\n"
                 "        maxHeight = getMeasuredHeight();\n")
    replace_once(CONTAINER,
                 "    public void applyViewBottom(",
                 "    public boolean cgMenuOnRight;\n\n    public void applyViewBottom(")

    # 1. the helper: enable the setting and long press, add the layout
    replace_once(HELPER, "    public boolean openMenuByLongPress() { return false; }\n", HELPER_METHODS)

    # 2. "Select" must stay reachable when long press opens the menu instead
    start = "        val show = /*chatActivity != null"
    end = "*/ false\n"
    path = root / INJECTOR
    data = path.read_text(encoding="utf-8")
    anchor = data.index("fun injectSelectMessage(")
    a = data.index(start, anchor)
    b = data.index(end, a) + len(end)
    data = data[:a] + (
        "        val show = chatActivity != null && chatActivity.messageMenuHelper.openMenuByLongPress() &&\n"
        "                type >= 2 && type != 20 && !message.isSponsored && !chatActivity.isInsideContainer &&\n"
        "                !(threadMessageObjects != null && threadMessageObjects.contains(message) && !chatActivity.isThreadChat)\n"
    ) + data[b:]
    path.write_text(data, encoding="utf-8")

    # 3. chat screen: place the popup, blur the background, draw the message at its new spot
    replace_once(CHAT,
                 "            final int finalPopupX = scrimPopupX = popupX;\n",
                 PLACEMENT + "            final int finalPopupX = scrimPopupX = popupX;\n")
    replace_once(CHAT,
                 "                dimBehindView(v, true);\n            }\n            hideHints(false);\n",
                 "                if (getMessageMenuHelper().isIosStyle()) {\n"
                 "                    dimBehindView(v, true, true);\n"
                 "                } else {\n"
                 "                    dimBehindView(v, true);\n"
                 "                }\n"
                 "            }\n"
                 "            cgScrimShiftY = cgShift;\n"
                 "            hideHints(false);\n")
    replace_once(CHAT,
                 "    private float scrimViewAlpha = 1f;\n",
                 "    private float scrimViewAlpha = 1f;\n    private float cgScrimShiftY;\n")
    replace_once(CHAT,
                 "            return;\n        }\n        if (this.scrimView != null) {\n            if (this.scrimView instanceof ChatActionCell) {\n",
                 "            return;\n        }\n        cgScrimShiftY = 0;\n        if (this.scrimView != null) {\n            if (this.scrimView instanceof ChatActionCell) {\n")

    path = root / CHAT
    data = path.read_text(encoding="utf-8")
    draw = "canvas.translate(chatListView.getLeft() + child.getX(), chatListView.getY() + child.getY());"
    if data.count(draw) != 1:
        raise SystemExit("Highlighted-message drawing hook not found exactly once.")
    at = data.index(draw)
    block = data.rindex("if (cell == null || !cell.getTransitionParams().animateBackgroundBoundsInner) {", 0, at)
    head = data[:block]
    body = data[block:at]
    top = "viewClipTop = Math.max(viewClipTop, chatListView.getY() + child.getY());"
    bottom = "viewClipBottom = Math.min(viewClipBottom, chatListView.getY() + child.getY() + child.getMeasuredHeight());"
    if body.count(top) != 1 or body.count(bottom) != 1:
        raise SystemExit("Highlighted-message clipping hook not found.")
    body = body.replace(top, "viewClipTop = Math.max(viewClipTop, chatListView.getY() + child.getY() + cgShiftY);")
    body = body.replace(bottom, "viewClipBottom = Math.min(viewClipBottom, chatListView.getY() + child.getY() + cgShiftY + child.getMeasuredHeight());")
    data = (head
            + "final float cgShiftY = cgShiftFor(child);\n                        "
            + body
            + "canvas.translate(chatListView.getLeft() + child.getX(), chatListView.getY() + child.getY() + cgShiftY);"
            + data[at + len(draw):])
    path.write_text(data, encoding="utf-8")

    replace_once(CHAT,
                 "float canvasOffsetY = chatListView.getY() + cell.getY() + cell.getPaddingTop();",
                 "float canvasOffsetY = chatListView.getY() + cell.getY() + cell.getPaddingTop() + cgShiftFor(cell);")
    replace_once(CHAT,
                 "canvas.translate(0, chatListView.getY());\n                            scrimGroup.transitionParams.cell.drawBackground(",
                 "canvas.translate(0, chatListView.getY() + cgShiftFor(scrimView));\n                            scrimGroup.transitionParams.cell.drawBackground(")
    replace_once(CHAT,
                 "    private void setScrimView(View scrimView) {\n",
                 SHIFT_METHOD + "    private void setScrimView(View scrimView) {\n")

    print("SafeGram iOS-style message menu installed.")


if __name__ == "__main__":
    main()
