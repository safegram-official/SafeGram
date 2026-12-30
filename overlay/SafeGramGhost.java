package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.tl.TL_account;

import java.security.SecureRandom;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Ghost Mode: что клиент не сообщает серверу, и пароль на раздел настроек. */
public final class SafeGramGhost {

    public static final String ENABLED = "enabled";
    public static final String READ = "hide_read";
    public static final String LISTENED = "hide_listened";
    public static final String ONLINE = "hide_online";
    public static final String TYPING = "hide_typing";
    public static final String STORIES = "hide_stories";
    public static final String READ_ON_REPLY = "read_on_reply";
    public static final String OFFLINE_AFTER_SEND = "offline_after_send";

    private static final String SALT = "password_salt";
    private static final String HASH = "password_hash";
    private static final String FAILS = "password_fails";
    private static final String LOCKED_UNTIL = "password_locked_until";

    private static final int MAX_FAILS = 5;
    private static final long LOCK_MS = 60_000L;

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_ghost", Context.MODE_PRIVATE);
    }

    /** По умолчанию выключены главный переключатель и «читать после ответа». */
    public static boolean get(String key) {
        return prefs().getBoolean(key, !ENABLED.equals(key) && !READ_ON_REPLY.equals(key));
    }

    public static boolean isEnabled() {
        return get(ENABLED);
    }

    public static boolean hides(String key) {
        return isEnabled() && get(key);
    }

    public static void set(String key, boolean value) {
        prefs().edit().putBoolean(key, value).apply();
        if (hides(ONLINE) && (ENABLED.equals(key) || ONLINE.equals(key))) {
            goOffline();
        }
    }

    /** Один раз сообщаем «не в сети», чтобы уже отправленный статус «в сети» не висел. */
    private static void goOffline() {
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated()) sendOffline(a);
        }
    }

    private static void sendOffline(int account) {
        if (!hides(ONLINE)) return;
        TL_account.updateStatus req = new TL_account.updateStatus();
        req.offline = true;
        ConnectionsManager.getInstance(account).sendRequest(req, null);
    }

    /** Вызывается при отправке сообщения или пересылке (не для отложенных). */
    public static void afterSend(int account, long dialogId) {
        if (hides(READ) && get(READ_ON_REPLY)) {
            AndroidUtilities.runOnUIThread(() -> MessagesController.getInstance(account).safeGramReadNow(dialogId));
        }
        if (hides(ONLINE) && get(OFFLINE_AFTER_SEND)) {
            // Сервер помечает «в сети» при отправке; дважды, на случай медленной сети.
            AndroidUtilities.runOnUIThread(() -> sendOffline(account), 1500);
            AndroidUtilities.runOnUIThread(() -> sendOffline(account), 8000);
        }
    }

    public static boolean hasPassword() {
        return prefs().getString(HASH, null) != null;
    }

    public static boolean setPassword(String password) {
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        String hash = hash(password, salt);
        if (hash == null) return false;
        prefs().edit()
                .putString(SALT, Base64.encodeToString(salt, Base64.NO_WRAP))
                .putString(HASH, hash)
                .remove(FAILS)
                .remove(LOCKED_UNTIL)
                .apply();
        return true;
    }

    public static void removePassword() {
        prefs().edit().remove(SALT).remove(HASH).remove(FAILS).remove(LOCKED_UNTIL).apply();
    }

    /** Сколько секунд ещё нельзя вводить пароль; 0 — можно. */
    public static long lockedSeconds() {
        long left = prefs().getLong(LOCKED_UNTIL, 0) - System.currentTimeMillis();
        if (left <= 0) return 0;
        return (Math.min(left, LOCK_MS) + 999) / 1000;
    }

    public static boolean checkPassword(String password) {
        if (lockedSeconds() > 0) return false;
        String salt = prefs().getString(SALT, null);
        String expected = prefs().getString(HASH, null);
        if (salt == null || expected == null) return false;
        String actual = hash(password, Base64.decode(salt, Base64.NO_WRAP));
        if (expected.equals(actual)) {
            prefs().edit().remove(FAILS).remove(LOCKED_UNTIL).apply();
            return true;
        }
        int fails = prefs().getInt(FAILS, 0) + 1;
        if (fails >= MAX_FAILS) {
            prefs().edit().putInt(FAILS, 0).putLong(LOCKED_UNTIL, System.currentTimeMillis() + LOCK_MS).apply();
        } else {
            prefs().edit().putInt(FAILS, fails).apply();
        }
        return false;
    }

    private static String hash(String password, byte[] salt) {
        try {
            PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, 10000, 160);
            byte[] key = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA1").generateSecret(spec).getEncoded();
            return Base64.encodeToString(key, Base64.NO_WRAP);
        } catch (Exception e) {
            FileLog.e(e);
            return null;
        }
    }

    private SafeGramGhost() {
    }
}
