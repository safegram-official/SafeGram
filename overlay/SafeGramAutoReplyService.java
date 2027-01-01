package org.telegram.messenger;

import android.app.Notification;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;

import androidx.core.app.NotificationChannelCompat;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.content.ContextCompat;

import org.telegram.tgnet.ConnectionsManager;
import org.telegram.ui.LaunchActivity;

import com.safegram.client.core.helpers.CGResourcesHelper;

/**
 * Держит приложение и связь с Telegram в фоне, пока включён автоответчик.
 * Работает только по выбору владельца и всегда видна уведомлением.
 */
public class SafeGramAutoReplyService extends Service {

    private static final int NOTIFICATION_ID = 1391;
    private static final String CHANNEL = "sgAutoReply";
    /** Аккаунты, чью связь служба сейчас не даёт приостановить. */
    private static final boolean[] held = new boolean[UserConfig.MAX_ACCOUNT_COUNT];

    /** Запускает или останавливает службу по переключателям автоответчика. */
    public static void sync() {
        Context context = ApplicationLoader.applicationContext;
        // До загрузки аккаунтов ничего не решаем, иначе работающую службу можно остановить по ошибке.
        if (context == null || !ApplicationLoader.applicationInited) {
            return;
        }
        try {
            Intent intent = new Intent(context, SafeGramAutoReplyService.class);
            if (SafeGramAutoReply.anyEnabled()) {
                ContextCompat.startForegroundService(context, intent);
            } else {
                context.stopService(intent);
            }
        } catch (Throwable e) {
            // Из фона Android иногда не разрешает запуск: служба вернётся при открытии приложения.
            FileLog.e(e);
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        try {
            showNotification();
        } catch (Exception e) {
            FileLog.e(e);
            stopSelf();
            return START_NOT_STICKY;
        }
        ApplicationLoader.postInitApplication();
        if (!SafeGramAutoReply.anyEnabled()) {
            stopSelf();
            return START_NOT_STICKY;
        }
        hold(true);
        return START_STICKY;
    }

    @Override
    public void onDestroy() {
        hold(false);
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private static void hold(boolean running) {
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            boolean want = running && UserConfig.getInstance(a).isClientActivated() && SafeGramAutoReply.isEnabled(a);
            if (want != held[a]) {
                held[a] = want;
                // Счётчик «приложение открыто»: сеть не засыпает, статус «в сети» от этого не появляется.
                ConnectionsManager.getInstance(a).setAppPaused(!want, false);
            }
        }
    }

    private void showNotification() {
        NotificationManagerCompat.from(this).createNotificationChannel(
                new NotificationChannelCompat.Builder(CHANNEL, NotificationManagerCompat.IMPORTANCE_LOW)
                        .setName("Автоответчик")
                        .build());
        Intent open = new Intent(this, LaunchActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        Notification notification = new NotificationCompat.Builder(this, CHANNEL)
                .setSmallIcon(CGResourcesHelper.INSTANCE.getResidentNotificationIcon())
                .setContentTitle("Автоответчик включён")
                .setContentText("SafeGram отвечает в фоне")
                .setShowWhen(false)
                .setOngoing(true)
                .setContentIntent(PendingIntent.getActivity(this, 0, open,
                        PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT))
                .build();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(NOTIFICATION_ID, notification);
        }
    }
}
