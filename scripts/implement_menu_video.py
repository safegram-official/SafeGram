#!/usr/bin/env python3
"""Меню сообщения как на видео: «зажать и довести», ряд значков, системный блюр,
клавиатура и экран настроек с предпросмотром. Дополняет implement_ios_menu.py.

Usage: implement_menu_video.py <prepared-upstream-directory>
"""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
client = java / "com/safegram/client"
chat = java / "org/telegram/ui/ChatActivity.java"
helper = client / "chats/ui/MessageMenuHelper.java"

UI = "com.safegram.client.chats.ui"


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"menu_video: {path.name}: ожидалось одно совпадение, найдено {found}: {old[:90]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


for name, folder in (
        ("SafeGramMenuGesture", "chats/ui"),
        ("MessageMenuCompactView", "chats/ui"),
        ("SafeGramSystemBlur", "chats/ui"),
        ("SafeGramMenuPreviewCell", "preferences/cells"),
        ("MessageMenuPreferencesEntry", "preferences")):
    shutil.copyfile(overlay / f"{name}.java", client / folder / f"{name}.java")

# 1. «Зажать и довести» вместо пустых заглушек.
replace(helper,
        "    public boolean onChatListTouchEvent(android.view.MotionEvent event) { return false; }\n"
        "    public boolean takeChatListCancel() { return false; }\n",
        "    private final SafeGramMenuGesture gesture = new SafeGramMenuGesture();\n"
        "    public boolean onChatListTouchEvent(android.view.MotionEvent event) { return gesture.onTouch(event); }\n"
        "    public boolean takeChatListCancel() { return gesture.takeCancel(); }\n"
        "    public void startSlide(SafeGramMenuGesture.MenuProvider menu) { gesture.start(menu); }\n")
replace(chat,
        "                if (!opened) getMessageMenuHelper().releasePress(view);\n",
        "                if (!opened) {\n"
        "                    getMessageMenuHelper().releasePress(view);\n"
        "                } else {\n"
        "                    chatListView.requestDisallowInterceptTouchEvent(true);\n"
        "                    getMessageMenuHelper().startSlide(() -> scrimPopupWindow == null ? null : scrimPopupWindow.getContentView());\n"
        "                }\n")
# Обычное нажатие тоже открывает меню.
replace(chat,
        "                if (getMessageMenuHelper().openMenuByLongPress()) {\n"
        "                    return;\n"
        "                }\n"
        "            }\n"
        "            createMenu(view, true, false, x, y, false);\n",
        "            }\n"
        "            createMenu(view, true, false, x, y, false);\n")

# 2. Ряд значков не должен обходить запрет копирования и пересылки и не должен оставаться от прошлого меню.
replace(chat,
        "            this.lastMessageMenuStatus = new MessageMenuStatus(allowReply, CGMessageMenuInjector.INSTANCE.canReplyDirectly(this, message),\n"
        "                    allowEdit, allowForward, allowCopy, allowCopyPhoto, allowCopyLink, allowDelete\n",
        "            this.lastMessageMenuStatus = new MessageMenuStatus(allowReply, CGMessageMenuInjector.INSTANCE.canReplyDirectly(this, message),\n"
        "                    allowEdit, allowForward && !noforwardsOrPaidMedia, allowCopy && !noforwardsOrPaidMedia,\n"
        "                    allowCopyPhoto && !noforwardsOrPaidMedia, allowCopyLink, allowDelete\n")
replace(chat,
        "        selectedObjectToEditCaption = null;\n"
        "        for (int a = 1; a >= 0; a--) {\n"
        "            selectedMessagesCanCopyIds[a].clear();\n",
        "        selectedObjectToEditCaption = null;\n"
        "        lastMessageMenuStatus = new MessageMenuStatus(false, false, false, false, false, false, false, false);\n"
        "        for (int a = 1; a >= 0; a--) {\n"
        "            selectedMessagesCanCopyIds[a].clear();\n")

# 3. Клавиатура: в стиле iOS прячется на время меню и возвращается, если включено «запоминать».
replace(chat,
        "        if (actionBar.isActionModeShowed() || isReport() || inPreviewMode) {\n"
        "            return false;\n"
        "        }\n"
        "        if (chatActivityEnterView != null) {\n"
        "            chatActivityEnterView.hideHints();\n"
        "        }\n"
        "\n"
        "        MessageObject message;\n",
        "        if (actionBar.isActionModeShowed() || isReport() || inPreviewMode) {\n"
        "            return false;\n"
        "        }\n"
        "        if (chatActivityEnterView != null) {\n"
        "            chatActivityEnterView.hideHints();\n"
        "        }\n"
        "        if (!cgKeyboardClosing && scrimPopupWindow == null && v instanceof ChatMessageCell && !isInsideContainer && !inBubbleMode\n"
        "                && getMessageMenuHelper().isIosStyle() && chatActivityEnterView != null && isKeyboardVisible()) {\n"
        "            cgKeyboardClosing = true;\n"
        "            cgRestoreKeyboard = SafeGramMessagesConfig.INSTANCE.getRememberKeyboardState();\n"
        "            chatActivityEnterView.closeKeyboard();\n"
        "            final View cgView = v;\n"
        "            final boolean cgSingle = single, cgList = listView, cgSearch = searchGroup, cgLong = longpress, cgSuggest = suggestEdit;\n"
        "            final float cgX = x, cgY = y;\n"
        "            AndroidUtilities.runOnUIThread(() -> {\n"
        "                if (cgView.getParent() == chatListView && scrimPopupWindow == null) {\n"
        "                    createMenu(cgView, cgSingle, cgList, cgX, cgY, cgSearch, cgLong, cgSuggest);\n"
        "                }\n"
        "                cgKeyboardClosing = false;\n"
        "                if (scrimPopupWindow == null && cgRestoreKeyboard) {\n"
        "                    cgRestoreKeyboard = false;\n"
        "                    chatActivityEnterView.openKeyboard();\n"
        "                }\n"
        "            }, 280);\n"
        "            return true;\n"
        "        }\n"
        "\n"
        "        MessageObject message;\n")
replace(chat,
        "                        chatActivityEnterView.getEditField().setAllowDrawCursor(true);\n"
        "                    }\n"
        "                    if (getMessageMenuHelper().allowNewMessageMenu()) {\n",
        "                        chatActivityEnterView.getEditField().setAllowDrawCursor(true);\n"
        "                    }\n"
        "                    if (cgRestoreKeyboard) {\n"
        "                        cgRestoreKeyboard = false;\n"
        "                        AndroidUtilities.runOnUIThread(() -> {\n"
        "                            if (chatActivityEnterView != null && getVisibleDialog() == null && !actionBar.isActionModeShowed()\n"
        "                                    && getParentLayout() != null && getParentLayout().getLastFragment() == ChatActivity.this) {\n"
        "                                chatActivityEnterView.openKeyboard();\n"
        "                            }\n"
        "                        }, 200);\n"
        "                    }\n"
        "                    if (getMessageMenuHelper().allowNewMessageMenu()) {\n")

# Открытое меню перестаёт передавать касания детям окна чата, поэтому палец
# после долгого нажатия отслеживается здесь, а не в списке сообщений.
replace(chat,
        "                final MessageMenuHelper menuHelper = getMessageMenuHelper();\n"
        "                if (menuHelper.onChatListTouchEvent(ev)) {\n"
        "                    if (menuHelper.takeChatListCancel()) {\n"
        "                        final MotionEvent cancel = MotionEvent.obtain(ev);\n"
        "                        cancel.setAction(MotionEvent.ACTION_CANCEL);\n"
        "                        cgTouchDown = false;\n"
        "                        super.dispatchTouchEvent(cancel);\n"
        "                        cancel.recycle();\n"
        "                    }\n"
        "                    return true;\n"
        "                }\n"
        "                return super.dispatchTouchEvent(ev);\n",
        "                return super.dispatchTouchEvent(ev);\n")
replace(chat,
        "            if ((scrimView != null && scrimView != actionBar.getBackButton()) || chatActivityEnterView != null && chatActivityEnterView.isStickersExpanded() && ev.getY() < expandY) {\n",
        "            if (getMessageMenuHelper().onChatListTouchEvent(ev)) {\n"
        "                if (getMessageMenuHelper().takeChatListCancel()) {\n"
        "                    final MotionEvent cancel = MotionEvent.obtain(ev);\n"
        "                    cancel.setAction(MotionEvent.ACTION_CANCEL);\n"
        "                    super.dispatchTouchEvent(cancel);\n"
        "                    cancel.recycle();\n"
        "                }\n"
        "                return true;\n"
        "            }\n"
        "            if ((scrimView != null && scrimView != actionBar.getBackButton()) || chatActivityEnterView != null && chatActivityEnterView.isStickersExpanded() && ev.getY() < expandY) {\n")

# С рядом значков меню без единого действия не открывается пустым.
replace(chat,
        "if (options.isEmpty() && optionsView == null && !MessageMenuCompactView.allowCompactStyle()) {",
        "if (options.isEmpty() && optionsView == null && !(MessageMenuCompactView.allowCompactStyle()\n"
        "                    && (lastMessageMenuStatus.allowReply() || lastMessageMenuStatus.allowEdit() || lastMessageMenuStatus.allowDelete()\n"
        "                    || lastMessageMenuStatus.allowForward() || lastMessageMenuStatus.allowCopy()\n"
        "                    || lastMessageMenuStatus.allowCopyPhoto() || lastMessageMenuStatus.allowCopyLink()))) {")

# 4. Системный блюр.
replace(chat,
        "    private float cgScrimShiftY;\n",
        "    private float cgScrimShiftY;\n"
        "    private boolean cgKeyboardClosing;\n"
        "    private boolean cgRestoreKeyboard;\n"
        f"    private {UI}.SafeGramSystemBlur cgSystemBlur;\n")
replace(chat,
        "            if (blur) {\n"
        "                ScrimOptions.makeGlobalBlurBitmaps((bitmapBg, bitmapOptions) -> {\n",
        "            if (cgSystemBlur != null) {\n"
        "                cgSystemBlur.release();\n"
        "                cgSystemBlur = null;\n"
        "            }\n"
        "            if (blur) {\n"
        f"                cgSystemBlur = {UI}.SafeGramSystemBlur.capture(scrimView instanceof ChatMessageCell && getMessageMenuHelper().isIosStyle());\n"
        "                ScrimOptions.makeGlobalBlurBitmaps((bitmapBg, bitmapOptions) -> {\n")
replace(chat,
        "                if (!enable) {\n"
        "                    if (scrimBlurBitmap != null) {\n",
        "                if (!enable) {\n"
        "                    if (cgSystemBlur != null) {\n"
        "                        cgSystemBlur.release();\n"
        "                        cgSystemBlur = null;\n"
        "                    }\n"
        "                    if (scrimBlurBitmap != null) {\n")

text = chat.read_text(encoding="utf-8")
anchor = "if (scrimBlurBitmapPaint.getAlpha() > 0) {"
if text.count(anchor) != 1:
    raise SystemExit("menu_video: не найдено место отрисовки размытия")
start = text.rindex("if (scrimBlurBitmapPaint != null) {", 0, text.index(anchor))
text = (text[:start]
        + "if (cgSystemBlur != null && cgSystemBlur.draw(canvas, getMeasuredWidth(), getMeasuredHeight(), scrimViewProgress)) {\n"
        + "                    // drawn by Android itself\n"
        + "                } else "
        + text[start:])
chat.write_text(text, encoding="utf-8")

print("menu_video: ok")
