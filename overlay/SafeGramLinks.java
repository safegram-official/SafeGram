package org.telegram.messenger;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.provider.Browser;
import android.widget.Toast;

/** «Блокировщик ссылок»: приглашения и рекламные ссылки, присланные другими приложениями. */
public final class SafeGramLinks {

    private static final String KEY = "SG_BlockLinks";

    private SafeGramLinks() {
    }

    public static boolean enabled() {
        return ApplicationLoader.applicationContext
                .getSharedPreferences("mainconfig", Context.MODE_PRIVATE).getBoolean(KEY, false);
    }

    public static void setEnabled(boolean value) {
        ApplicationLoader.applicationContext
                .getSharedPreferences("mainconfig", Context.MODE_PRIVATE).edit().putBoolean(KEY, value).apply();
    }

    public static boolean blocks(Activity activity, Intent intent, Uri data) {
        if (data == null || !enabled()) {
            return false;
        }
        // Ссылки, открытые внутри самого приложения, помечены его именем.
        if (activity.getPackageName().equals(intent.getStringExtra(Browser.EXTRA_APPLICATION_ID))) {
            return false;
        }
        if (!SafeGramRules.isInviteOrPromoLink(data.toString())) {
            return false;
        }
        Toast.makeText(activity, "Ссылка заблокирована: приглашение или реклама из другого приложения",
                Toast.LENGTH_LONG).show();
        return true;
    }
}
