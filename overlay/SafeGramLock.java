package org.telegram.messenger;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.SystemClock;

import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.CallLogActivity;
import org.telegram.ui.SettingsActivity;

import com.safegram.client.chats.helpers.ChatsPasswordHelper;
import com.safegram.client.core.CGBiometricPrompt;

/** Замки на «Историю вызовов» и «Настройки» и пауза между запросами биометрии. */
public final class SafeGramLock {

    private SafeGramLock() {}

    public static final String CALLS = "SG_LockCalls";
    public static final String SETTINGS = "SG_LockSettings";
    private static final String TIMEOUT = "SG_LockTimeout";

    private static long unlockedAt;

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("mainconfig", Context.MODE_PRIVATE);
    }

    public static boolean isOn(String key) {
        return prefs().getBoolean(key, false);
    }

    public static void set(String key, boolean value) {
        prefs().edit().putBoolean(key, value).apply();
    }

    public static int getTimeout() {
        return prefs().getInt(TIMEOUT, 0);
    }

    public static void setTimeout(int seconds) {
        prefs().edit().putInt(TIMEOUT, seconds).apply();
        unlockedAt = 0;
    }

    public static boolean needsUnlock() {
        return !SafeGramRules.unlockStillValid(SystemClock.elapsedRealtime(), unlockedAt, getTimeout());
    }

    private static boolean locked(String key) {
        return isOn(key) && ChatsPasswordHelper.getInstance(UserConfig.selectedAccount).checkBiometricAvailable()
                && needsUnlock();
    }

    public static boolean callsLocked() {
        return locked(CALLS);
    }

    public static boolean settingsLocked() {
        return locked(SETTINGS);
    }

    public static boolean blocks(BaseFragment fragment) {
        return fragment instanceof CallLogActivity && callsLocked()
                || fragment instanceof SettingsActivity && settingsLocked();
    }

    public static void prompt(Activity activity, Runnable success) {
        prompt(activity, success, null);
    }

    /** Открытие закрытого раздела: в пределах выбранной паузы отпечаток не спрашивается. */
    public static void prompt(Activity activity, Runnable success, Runnable fail) {
        if (activity == null) {
            return;
        }
        if (!needsUnlock()) {
            success.run();
            return;
        }
        CGBiometricPrompt.prompt(activity, () -> {
            unlockedAt = SystemClock.elapsedRealtime();
            success.run();
        }, fail);
    }
}
