package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;
import android.text.InputType;
import android.util.Base64;
import android.widget.LinearLayout;
import android.widget.Toast;

import org.json.JSONObject;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

import com.safegram.client.core.configs.SafeGramMessagesConfig;

/**
 * Расшифровка голосовых через Whisper (Cloudflare Workers AI) с учётными данными владельца.
 * Токен лежит только в памяти приложения на телефоне и никуда, кроме Cloudflare, не отправляется.
 */
public final class SafeGramWhisper {

    private SafeGramWhisper() {}

    private static final int MAX_BYTES = 20 * 1024 * 1024;

    public interface Result {
        /** Ровно один из аргументов не null. Вызывается в главном потоке. */
        void done(String text, String error);
    }

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_whisper", Context.MODE_PRIVATE);
    }

    private static String accountId() {
        return prefs().getString("account_id", "");
    }

    private static String token() {
        return prefs().getString("token", "");
    }

    public static boolean hasCredentials() {
        return SafeGramRules.isCloudflareAccountId(accountId()) && SafeGramRules.isCloudflareToken(token());
    }

    public static void clearCredentials() {
        prefs().edit().clear().apply();
    }

    /** Должно ли это сообщение расшифровываться через Cloudflare. Секретные чаты — никогда. */
    public static boolean use(MessageObject message) {
        if (message == null || message.messageOwner == null || !message.isVoice() && !message.isRoundVideo()
                || DialogObject.isEncryptedDialog(message.getDialogId())) {
            return false;
        }
        int provider = SafeGramMessagesConfig.INSTANCE.getVoiceTranscriptionProvider();
        if (provider == SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_WHISPER) {
            return true;
        }
        return provider == SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_AUTO && hasCredentials()
                && !UserConfig.getInstance(message.currentAccount).isPremium();
    }

    public static void transcribe(MessageObject message, Result result) {
        if (!hasCredentials()) {
            result.done(null, "Укажите учётные данные Cloudflare в настройках сообщений SafeGram.");
            return;
        }
        final int account = message.currentAccount;
        File file = FileLoader.getInstance(account).getPathToMessage(message.messageOwner);
        if (file != null && file.exists()) {
            upload(file, result);
            return;
        }
        final String name = FileLoader.getAttachFileName(message.getDocument());
        final NotificationCenter center = NotificationCenter.getInstance(account);
        final NotificationCenter.NotificationCenterDelegate observer = new NotificationCenter.NotificationCenterDelegate() {
            @Override
            public void didReceivedNotification(int id, int acc, Object... args) {
                if (!name.equals(args[0])) return;
                center.removeObserver(this, NotificationCenter.fileLoaded);
                center.removeObserver(this, NotificationCenter.fileLoadFailed);
                if (id == NotificationCenter.fileLoaded && args.length > 1 && args[1] instanceof File) {
                    upload((File) args[1], result);
                } else {
                    result.done(null, "Не удалось скачать запись.");
                }
            }
        };
        center.addObserver(observer, NotificationCenter.fileLoaded);
        center.addObserver(observer, NotificationCenter.fileLoadFailed);
        FileLoader.getInstance(account).loadFile(message.getDocument(), message, FileLoader.PRIORITY_HIGH, 0);
    }

    private static void upload(File file, Result result) {
        final String id = accountId();
        final String token = token();
        new Thread(() -> {
            String text = null;
            String error = null;
            HttpURLConnection connection = null;
            try {
                if (file.length() > MAX_BYTES) {
                    error = SafeGramRules.whisperError(413);
                } else {
                    JSONObject body = new JSONObject();
                    body.put("audio", Base64.encodeToString(read(new FileInputStream(file)), Base64.NO_WRAP));
                    byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
                    connection = (HttpURLConnection) new URL(SafeGramRules.whisperUrl(id)).openConnection();
                    connection.setInstanceFollowRedirects(false);
                    connection.setConnectTimeout(15000);
                    connection.setReadTimeout(60000);
                    connection.setRequestMethod("POST");
                    connection.setDoOutput(true);
                    connection.setRequestProperty("Authorization", "Bearer " + token);
                    connection.setRequestProperty("Content-Type", "application/json");
                    try (OutputStream out = connection.getOutputStream()) {
                        out.write(bytes);
                    }
                    int status = connection.getResponseCode();
                    if (status == 200) {
                        JSONObject answer = new JSONObject(new String(read(connection.getInputStream()), StandardCharsets.UTF_8));
                        text = answer.getJSONObject("result").optString("text", "").trim();
                        if (text.isEmpty()) {
                            text = null;
                            error = "Речь не распознана.";
                        }
                    } else {
                        error = SafeGramRules.whisperError(status);
                    }
                }
            } catch (Exception e) {
                FileLog.e(e);
                text = null;
                error = "Нет связи с Cloudflare. Проверьте интернет.";
            } finally {
                if (connection != null) connection.disconnect();
            }
            final String finalText = text;
            final String finalError = error;
            AndroidUtilities.runOnUIThread(() -> result.done(finalText, finalError));
        }, "safegram-whisper").start();
    }

    private static byte[] read(InputStream stream) throws java.io.IOException {
        try (InputStream in = stream) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buffer = new byte[16 * 1024];
            int count;
            while ((count = in.read(buffer)) > 0) {
                out.write(buffer, 0, count);
            }
            return out.toByteArray();
        }
    }

    public static void showCredentials(Context context) {
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        EditTextBoldCursor idField = field(context, "Account ID", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        EditTextBoldCursor tokenField = field(context, hasCredentials() ? "Токен сохранён (пусто — не менять)" : "API-токен",
                InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        idField.setText(accountId());
        layout.addView(idField, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 44, 24, 0, 24, 8));
        layout.addView(tokenField, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 44, 24, 0, 24, 8));
        new AlertDialog.Builder(context)
                .setTitle("Учётные данные Cloudflare")
                .setMessage("В панели Cloudflare откройте Workers AI → «Use REST API»: там создаётся токен и виден Account ID.")
                .setView(layout)
                .setPositiveButton("Сохранить", (dialog, which) -> {
                    String id = idField.getText().toString().trim();
                    String token = tokenField.getText().toString().trim();
                    if (token.isEmpty()) token = token();
                    if (!SafeGramRules.isCloudflareAccountId(id) || !SafeGramRules.isCloudflareToken(token)) {
                        Toast.makeText(context, "Не сохранено: проверьте Account ID и токен.", Toast.LENGTH_LONG).show();
                        return;
                    }
                    prefs().edit().putString("account_id", id).putString("token", token).apply();
                    Toast.makeText(context, "Сохранено на этом телефоне.", Toast.LENGTH_SHORT).show();
                })
                .setNegativeButton("Отмена", null)
                .setNeutralButton("Удалить", (dialog, which) -> clearCredentials())
                .show();
    }

    private static EditTextBoldCursor field(Context context, String hint, int type) {
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setInputType(type);
        field.setHint(hint);
        field.setTextSize(1, 16);
        field.setSingleLine(true);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setHintTextColor(Theme.getColor(Theme.key_dialogTextHint));
        field.setCursorColor(Theme.getColor(Theme.key_dialogTextBlack));
        return field;
    }
}
