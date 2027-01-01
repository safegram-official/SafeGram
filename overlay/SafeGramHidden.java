package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.ui.LaunchActivity;

import java.util.HashSet;
import java.util.Set;

/**
 * Скрытые аккаунты: не видны в списках аккаунтов, пока не введён код.
 * Это скрытие от постороннего взгляда, а не шифрование: данные аккаунта остаются на телефоне.
 */
public final class SafeGramHidden {

    private static final String IDS = "ids";
    private static final String CODE = "code";
    private static final String NOTIFY = "notify";
    private static final String ON_BACKGROUND = "hide_on_background";

    /** Показаны ли скрытые аккаунты сейчас. Только в памяти: после перезапуска они снова скрыты. */
    private static volatile boolean revealed;

    private SafeGramHidden() {
    }

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_hidden", Context.MODE_PRIVATE);
    }

    private static Set<String> ids() {
        return new HashSet<>(prefs().getStringSet(IDS, new HashSet<>()));
    }

    /** Отмечен ли аккаунт как скрытый (даже если сейчас показан). */
    public static boolean marked(int account) {
        if (!UserConfig.getInstance(account).isClientActivated()) {
            return false;
        }
        return prefs().getStringSet(IDS, new HashSet<>())
                .contains(String.valueOf(UserConfig.getInstance(account).getClientUserId()));
    }

    /** Нужно ли сейчас убирать аккаунт из списков. */
    public static boolean isHidden(int account) {
        return !revealed && marked(account);
    }

    /** Молчат ли уведомления этого аккаунта. */
    public static boolean muted(int account) {
        return isHidden(account) && !notifications();
    }

    public static boolean revealed() {
        return revealed;
    }

    public static boolean hasCode() {
        return prefs().contains(CODE);
    }

    public static void setCode(String code) {
        byte[] salt = new byte[16];
        Utilities.random.nextBytes(salt);
        prefs().edit().putString(CODE, SafeGramRules.hashCode(code, salt)).apply();
    }

    public static boolean checkCode(String code) {
        return SafeGramRules.codeMatches(prefs().getString(CODE, null), code);
    }

    public static boolean notifications() {
        return prefs().getBoolean(NOTIFY, false);
    }

    public static void setNotifications(boolean value) {
        prefs().edit().putBoolean(NOTIFY, value).apply();
        refreshNotifications();
    }

    public static boolean fingerprint() {
        return prefs().getBoolean("fingerprint", false);
    }

    public static void setFingerprint(boolean value) {
        prefs().edit().putBoolean("fingerprint", value).apply();
    }

    public static boolean hideOnBackground() {
        return prefs().getBoolean(ON_BACKGROUND, false);
    }

    public static void setHideOnBackground(boolean value) {
        prefs().edit().putBoolean(ON_BACKGROUND, value).apply();
    }

    /** Первый аккаунт, не отмеченный как скрытый, кроме указанного; -1, если такого нет. */
    private static int firstVisible(int except) {
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (a != except && UserConfig.getInstance(a).isClientActivated() && !marked(a)) {
                return a;
            }
        }
        return -1;
    }

    /** Хотя бы один аккаунт всегда остаётся обычным, иначе приложению нечего показать. */
    public static boolean canHide(int account) {
        return firstVisible(account) >= 0;
    }

    public static void setMarked(int account, boolean value) {
        if (value && !canHide(account)) {
            return;
        }
        Set<String> ids = ids();
        String id = String.valueOf(UserConfig.getInstance(account).getClientUserId());
        if (value) {
            ids.add(id);
        } else {
            ids.remove(id);
        }
        prefs().edit().putStringSet(IDS, ids).apply();
        MediaDataController.getInstance(account).buildShortcuts();
        refreshNotifications();
    }

    public static void reveal() {
        revealed = true;
        refreshNotifications();
    }

    public static void conceal() {
        if (!revealed) {
            return;
        }
        revealed = false;
        refreshNotifications();
    }

    /** Полностью выключает функцию: все аккаунты снова обычные. */
    public static void disable() {
        SharedPreferences.Editor editor = prefs().edit()
                .remove(IDS).remove(NOTIFY).remove(ON_BACKGROUND).remove("fingerprint");
        // Код нужен, пока им закрыт скрытый раздел с чатами.
        if (!SafeGramHiddenChats.any()) {
            editor.remove(CODE);
        }
        editor.apply();
        revealed = false;
        refreshNotifications();
    }

    /** Если открыт скрытый аккаунт, переключается на обычный. */
    public static void leaveHidden() {
        LaunchActivity activity = LaunchActivity.instance;
        if (activity == null || !isHidden(UserConfig.selectedAccount)) {
            return;
        }
        int visible = firstVisible(-1);
        if (visible >= 0) {
            activity.switchToAccount(visible, true);
        }
    }

    private static final long BACKGROUND_DELAY = 30_000;
    private static long leftAt;
    private static final Runnable concealLater = SafeGramHidden::conceal;

    /** Приложение свернули. */
    public static void background() {
        if (revealed && hideOnBackground()) {
            leftAt = android.os.SystemClock.elapsedRealtime();
            AndroidUtilities.runOnUIThread(concealLater, BACKGROUND_DELAY);
        }
    }

    /** Приложение снова открыто. Задержка нужна, чтобы выбор файла не прятал аккаунт. */
    public static void foreground() {
        AndroidUtilities.cancelRunOnUIThread(concealLater);
        if (leftAt != 0 && android.os.SystemClock.elapsedRealtime() - leftAt >= BACKGROUND_DELAY) {
            conceal();
        }
        leftAt = 0;
        AndroidUtilities.runOnUIThread(SafeGramHidden::leaveHidden);
    }

    /** При запуске не даёт скрытому аккаунту мелькнуть на экране. */
    public static void startOnVisible() {
        if (!isHidden(UserConfig.selectedAccount)) {
            return;
        }
        int visible = firstVisible(-1);
        if (visible >= 0) {
            UserConfig.selectedAccount = visible;
            UserConfig.getInstance(0).saveConfig(false);
        }
    }

    public static void toggle() {
        if (revealed) {
            conceal();
            leaveHidden();
        } else {
            reveal();
        }
    }

    private static void refreshNotifications() {
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated()) {
                NotificationsController.getInstance(a).showNotifications();
            }
        }
    }
}
