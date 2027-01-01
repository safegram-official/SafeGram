package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.LaunchActivity;

/** Автоответчик: заданный текст в личные чаты, пока владелец не отвечает. */
public final class SafeGramAutoReply {

    private SafeGramAutoReply() {}

    public static final String DEFAULT_TEXT =
            "Я сейчас не могу ответить. Напишу чуть позже.\n~~~~~~\nАвтоответчик";

    private static boolean sending;

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_autoreply", Context.MODE_PRIVATE);
    }

    private static long me(int account) {
        return UserConfig.getInstance(account).getClientUserId();
    }

    public static boolean isEnabled(int account) {
        return prefs().getBoolean("on_" + me(account), false);
    }

    public static void setEnabled(int account, boolean value) {
        prefs().edit().putBoolean("on_" + me(account), value).apply();
        SafeGramAutoReplyService.sync();
    }

    public static boolean anyEnabled() {
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated() && isEnabled(a)) {
                return true;
            }
        }
        return false;
    }

    public static String getText(int account) {
        return prefs().getString("text_" + me(account), DEFAULT_TEXT);
    }

    public static void setText(int account, String text) {
        String value = text == null ? "" : text.trim();
        if (value.isEmpty()) {
            prefs().edit().remove("text_" + me(account)).apply();
        } else {
            prefs().edit().putString("text_" + me(account), value).apply();
        }
    }

    public static void clear() {
        prefs().edit().clear().apply();
        SafeGramAutoReplyService.sync();
    }

    /** true, пока отправляется сам автоответ: он не считается ответом владельца. */
    public static boolean isSending() {
        return sending;
    }

    /** Владелец сам написал в чат. */
    public static void onOutgoing(int account, long dialogId) {
        if (dialogId > 0 && isEnabled(account)) {
            rememberOwn(account, dialogId, now(account));
        }
    }

    private static void rememberOwn(int account, long dialogId, long time) {
        String key = "own_" + me(account) + "_" + dialogId;
        if (time > prefs().getLong(key, 0)) {
            prefs().edit().putLong(key, time).apply();
        }
    }

    private static long now(int account) {
        return ConnectionsManager.getInstance(account).getCurrentTime();
    }

    /** Новое сообщение с сервера: обычное обновление, короткое или догрузка после перерыва. */
    public static void onMessage(int account, TLRPC.Message message) {
        long dialogId = message.dialog_id;
        if (dialogId <= 0 || DialogObject.isEncryptedDialog(dialogId) || !isEnabled(account) || dialogId == me(account)) {
            return;
        }
        if (message.out) {
            rememberOwn(account, dialogId, message.date);
            return;
        }
        if (message.action != null) {
            return;
        }
        final int date = message.date;
        AndroidUtilities.runOnUIThread(() -> reply(account, dialogId, date), 1500);
    }

    private static void reply(int account, long userId, int messageDate) {
        if (!isEnabled(account)) {
            return;
        }
        TLRPC.User user = MessagesController.getInstance(account).getUser(userId);
        if (user == null || user.bot || user.deleted || user.self || user.support
                || user.send_paid_messages_stars > 0 || SafeGramRules.isServiceAccount(userId)) {
            return;
        }
        if (!ApplicationLoader.mainInterfacePaused && UserConfig.selectedAccount == account) {
            BaseFragment fragment = LaunchActivity.getSafeLastFragment();
            if (fragment instanceof ChatActivity && ((ChatActivity) fragment).getDialogId() == userId) {
                return;
            }
        }
        String replyKey = "last_" + me(account) + "_" + userId;
        long now = now(account);
        if (!SafeGramRules.shouldAutoReply(now, messageDate, prefs().getLong(replyKey, 0),
                prefs().getLong("own_" + me(account) + "_" + userId, 0))) {
            return;
        }
        prefs().edit().putLong(replyKey, now).apply();
        sending = true;
        try {
            SendMessagesHelper.getInstance(account).sendMessage(
                    SendMessagesHelper.SendMessageParams.of(getText(account), userId));
        } finally {
            sending = false;
        }
    }
}
