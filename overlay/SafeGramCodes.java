package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.ui.LaunchActivity;

/**
 * Дополнительные коды для экрана блокировки: свой код у каждого аккаунта и тревожный код.
 * Хранятся только на телефоне, в виде солёного SHA-256.
 */
public final class SafeGramCodes {

    private SafeGramCodes() {}

    public static final int NONE = -2;
    public static final int PANIC = -1;
    private static final String PANIC_KEY = "panic";

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_codes", Context.MODE_PRIVATE);
    }

    private static String accountKey(int account) {
        return "acc_" + UserConfig.getInstance(account).getClientUserId();
    }

    private static void save(String key, String code) {
        if (code == null) {
            prefs().edit().remove(key).apply();
            return;
        }
        byte[] salt = new byte[16];
        Utilities.random.nextBytes(salt);
        prefs().edit().putString(key, SafeGramRules.hashCode(code, salt)).apply();
    }

    public static boolean hasAccountCode(int account) {
        return prefs().contains(accountKey(account));
    }

    public static boolean hasPanicCode() {
        return prefs().contains(PANIC_KEY);
    }

    public static void setAccountCode(int account, String code) {
        save(accountKey(account), code);
    }

    public static void setPanicCode(String code) {
        save(PANIC_KEY, code);
    }

    /** Подходит ли код: тревожный, номер аккаунта или ничего. */
    public static int match(String code) {
        SharedPreferences prefs = prefs();
        if (SafeGramRules.codeMatches(prefs.getString(PANIC_KEY, null), code)) {
            return PANIC;
        }
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated()
                    && SafeGramRules.codeMatches(prefs.getString(accountKey(a), null), code)) {
                return a;
            }
        }
        return NONE;
    }

    /** Выполняется после того, как экран блокировки принял код. */
    public static void apply(int match) {
        if (match == PANIC) {
            panic();
        } else if (match >= 0) {
            AndroidUtilities.runOnUIThread(() -> {
                if (LaunchActivity.instance != null && UserConfig.getInstance(match).isClientActivated()) {
                    // Свой код аккаунта показывает его, даже если он скрытый.
                    if (SafeGramHidden.marked(match)) {
                        SafeGramHidden.reveal();
                    }
                    LaunchActivity.instance.switchToAccount(match, true);
                }
            }, 250);
        }
    }

    /** Выход из всех аккаунтов. Текущий — последним, чтобы приложение не переключалось по кругу. */
    private static void panic() {
        prefs().edit().clear().apply();
        SafeGramHidden.disable();
        SafeGramWhisper.clearCredentials();
        SafeGramAutoReply.clear();
        int current = UserConfig.selectedAccount;
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (a != current && UserConfig.getInstance(a).isClientActivated()) {
                MessagesController.getInstance(a).performLogout(1);
            }
        }
        if (UserConfig.getInstance(current).isClientActivated()) {
            MessagesController.getInstance(current).performLogout(1);
        }
    }
}
