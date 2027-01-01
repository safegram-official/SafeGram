package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.tgnet.TLRPC;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Set;

/**
 * «Скрытый раздел»: выбранные чаты убраны из списка чатов и не присылают уведомлений.
 * В поиске и в «Поделиться» они остаются.
 */
public final class SafeGramHiddenChats {

    private SafeGramHiddenChats() {
    }

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_hidden_chats", Context.MODE_PRIVATE);
    }

    private static String key(int account) {
        return "chats_" + UserConfig.getInstance(account).getClientUserId();
    }

    private static Set<String> ids(int account) {
        return prefs().getStringSet(key(account), new HashSet<>());
    }

    public static boolean isHidden(int account, long dialogId) {
        return ids(account).contains(String.valueOf(dialogId));
    }

    /** Есть ли скрытые чаты хоть у одного аккаунта. */
    public static boolean any() {
        for (Object value : prefs().getAll().values()) {
            if (value instanceof Set && !((Set<?>) value).isEmpty()) {
                return true;
            }
        }
        return false;
    }

    public static ArrayList<Long> list(int account) {
        ArrayList<Long> result = new ArrayList<>();
        for (String id : ids(account)) {
            result.add(Long.parseLong(id));
        }
        return result;
    }

    public static void set(int account, long dialogId, boolean hidden) {
        Set<String> ids = new HashSet<>(ids(account));
        if (hidden) {
            ids.add(String.valueOf(dialogId));
        } else {
            ids.remove(String.valueOf(dialogId));
        }
        prefs().edit().putStringSet(key(account), ids).apply();
        NotificationsController.getInstance(account).removeNotificationsForDialog(dialogId);
        MediaDataController.getInstance(account).buildShortcuts();
        NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.dialogsNeedReload);
    }

    public static ArrayList<TLRPC.Dialog> filter(int account, ArrayList<TLRPC.Dialog> dialogs) {
        Set<String> hidden = ids(account);
        if (hidden.isEmpty() || dialogs == null) {
            return dialogs;
        }
        ArrayList<TLRPC.Dialog> result = new ArrayList<>(dialogs.size());
        for (TLRPC.Dialog dialog : dialogs) {
            if (dialog == null || !hidden.contains(String.valueOf(dialog.id))) {
                result.add(dialog);
            }
        }
        return result;
    }
}
