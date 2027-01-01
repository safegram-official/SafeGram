package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;

import java.util.ArrayList;

/** «Шаблоны сообщений»: готовые тексты, хранятся только на телефоне. */
public final class SafeGramTemplates {

    private SafeGramTemplates() {
    }

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_templates", Context.MODE_PRIVATE);
    }

    public static ArrayList<String> list() {
        ArrayList<String> result = new ArrayList<>();
        try {
            JSONArray array = new JSONArray(prefs().getString("list", "[]"));
            for (int i = 0; i < array.length(); i++) {
                result.add(array.getString(i));
            }
        } catch (Exception e) {
            FileLog.e(e);
        }
        return result;
    }

    private static void save(ArrayList<String> values) {
        prefs().edit().putString("list", new JSONArray(values).toString()).apply();
    }

    public static void add(String text) {
        if (text == null || text.trim().isEmpty()) {
            return;
        }
        ArrayList<String> values = list();
        values.add(text.trim());
        save(values);
    }

    public static void remove(int index) {
        ArrayList<String> values = list();
        if (index >= 0 && index < values.size()) {
            values.remove(index);
            save(values);
        }
    }
}
