package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.telegram.tgnet.ConnectionsManager;
import org.telegram.ui.ActionBar.AlertDialog;

/** Небольшие переключатели чатов и дополнения «Призрака». Всё по умолчанию выключено. */
public final class SafeGramTweaks {

    public static final String NO_GREETING = "no_greeting";
    public static final String COMMA_MENTION = "comma_mention";
    public static final String NO_TAIL = "no_tail";
    public static final String SILENT = "silent";
    public static final String TITLE_ACCOUNT = "title_account";
    public static final String GHOST_SCHEDULE = "ghost_schedule";
    public static final String GHOST_STORIES_ASK = "ghost_stories_ask";

    /** Задержка отправки в «Призраке», секунды. Меньше 10 сервер отправил бы сразу. */
    private static final int SCHEDULE_DELAY = 12;

    private static boolean askedStories;

    private SafeGramTweaks() {
    }

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_tweaks", Context.MODE_PRIVATE);
    }

    public static boolean get(String key) {
        return prefs().getBoolean(key, false);
    }

    public static void toggle(String key) {
        prefs().edit().putBoolean(key, !get(key)).apply();
    }

    /** Запятая после упоминания, если оно открывает сообщение. */
    public static String afterMention(int start) {
        return start == 0 && get(COMMA_MENTION) ? ", " : " ";
    }

    public static String title(int account, String fallback) {
        if (!get(TITLE_ACCOUNT)) {
            return fallback;
        }
        String name = UserObject.getFirstName(UserConfig.getInstance(account).getCurrentUser());
        return name == null || name.isEmpty() ? fallback : name;
    }

    /**
     * Время отложенной отправки в «Призраке» или 0, если отправлять сразу.
     * Секретные чаты и «Избранное» не откладываются.
     */
    public static int ghostSchedule(int account, long dialogId) {
        if (!SafeGramGhost.hides(SafeGramGhost.ONLINE) || !get(GHOST_SCHEDULE)
                || dialogId == 0 || DialogObject.isEncryptedDialog(dialogId)
                || dialogId == UserConfig.getInstance(account).getClientUserId()) {
            return 0;
        }
        return ConnectionsManager.getInstance(account).getCurrentTime() + SCHEDULE_DELAY;
    }

    /**
     * Предлагает включить «Призрак» перед историей.
     *
     * @return true, если показан вопрос и открывать сейчас не нужно
     */
    public static boolean askGhost(Context context, Runnable open) {
        if (askedStories || context == null || !get(GHOST_STORIES_ASK) || SafeGramGhost.hides(SafeGramGhost.STORIES)) {
            return false;
        }
        Runnable proceed = () -> {
            askedStories = true;
            try {
                open.run();
            } finally {
                askedStories = false;
            }
        };
        new AlertDialog.Builder(context)
                .setTitle("Призрак")
                .setMessage("Включить режим призрака, чтобы автор не увидел ваш просмотр?")
                .setPositiveButton("Включить и открыть", (dialog, which) -> {
                    SafeGramGhost.set(SafeGramGhost.STORIES, true);
                    SafeGramGhost.set(SafeGramGhost.ENABLED, true);
                    proceed.run();
                })
                .setNegativeButton("Открыть так", (dialog, which) -> proceed.run())
                .show();
        return true;
    }
}
