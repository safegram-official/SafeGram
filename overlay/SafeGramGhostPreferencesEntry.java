package com.safegram.client.preferences;

import android.content.Context;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.FrameLayout;

import org.telegram.messenger.ContactsController;
import org.telegram.messenger.SafeGramGhost;
import org.telegram.messenger.SafeGramTweaks;
import org.telegram.messenger.Utilities;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.BulletinFactory;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.PrivacyControlActivity;

import java.util.ArrayList;

import com.safegram.client.core.configs.SafeGramPrivacyConfig;
import com.safegram.client.preferences.helpers.SettingsHelper;

public class SafeGramGhostPreferencesEntry extends BaseCGPreferencesEntry {

    private static final int MIN_PASSWORD = 4;

    private final int enabledRow = 1;
    private final int readRow = 2;
    private final int listenedRow = 3;
    private final int onlineRow = 4;
    private final int typingRow = 5;
    private final int storiesRow = 6;
    private final int lastSeenRow = 7;
    private final int screenRow = 8;
    private final int passwordRow = 9;
    private final int removePasswordRow = 10;
    private final int readOnReplyRow = 11;
    private final int offlineAfterSendRow = 12;
    private final int scheduleRow = 13;
    private final int storiesAskRow = 14;

    /** Единственный вход в раздел: если задан пароль, сначала спрашиваем его. */
    public static void open(BaseFragment from) {
        if (from == null || from.getContext() == null) return;
        if (!SafeGramGhost.hasPassword()) {
            from.presentFragment(new SafeGramGhostPreferencesEntry());
            return;
        }
        checkPassword(from, "Пароль режима призрака", () -> from.presentFragment(new SafeGramGhostPreferencesEntry()));
    }

    @Override
    protected CharSequence getTitle() {
        return "Призрак";
    }

    @Override
    public void onResume() {
        super.onResume();
        updateRows(false);
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        boolean enabled = SafeGramGhost.isEnabled();

        items.add(UItem.asHeader("Главное"));
        items.add(SettingsHelper.asSwitchCG(enabledRow, "Режим призрака", "Главный переключатель")
                .setChecked(enabled));
        items.add(UItem.asShadow("Пункты ниже действуют, только когда режим призрака включён."));

        items.add(UItem.asHeader("Что скрывать"));
        items.add(ghostSwitch(readRow, SafeGramGhost.READ, "Прочтение сообщений",
                "Не отправлять отметку «прочитано»", enabled));
        items.add(ghostSwitch(readOnReplyRow, SafeGramGhost.READ_ON_REPLY, "Читать после ответа",
                "Отметить чат прочитанным, когда вы отвечаете", enabled && SafeGramGhost.get(SafeGramGhost.READ)));
        items.add(ghostSwitch(listenedRow, SafeGramGhost.LISTENED, "Прослушивание",
                "Не отмечать голосовые и видеосообщения", enabled));
        items.add(ghostSwitch(onlineRow, SafeGramGhost.ONLINE, "Статус «в сети»",
                "Не сообщать, что вы в сети", enabled));
        items.add(ghostSwitch(offlineAfterSendRow, SafeGramGhost.OFFLINE_AFTER_SEND, "Уходить из сети",
                "Сразу после отправки сообщения", enabled && SafeGramGhost.get(SafeGramGhost.ONLINE)));
        items.add(SettingsHelper.asSwitchCG(scheduleRow, "Отправлять через отложку",
                        "Сообщение уходит примерно через 12 секунд, без статуса «в сети»")
                .setChecked(SafeGramTweaks.get(SafeGramTweaks.GHOST_SCHEDULE))
                .setEnabled(enabled && SafeGramGhost.get(SafeGramGhost.ONLINE)));
        items.add(ghostSwitch(typingRow, SafeGramGhost.TYPING, "«Печатает…»",
                "Не показывать набор текста и запись", enabled));
        items.add(ghostSwitch(storiesRow, SafeGramGhost.STORIES, "Просмотр историй",
                "Не отправлять отметку о просмотре", enabled));
        items.add(SettingsHelper.asSwitchCG(storiesAskRow, "Предлагать перед историями",
                        "Спрашивать, включить ли призрак")
                .setChecked(SafeGramTweaks.get(SafeGramTweaks.GHOST_STORIES_ASK)));
        items.add(UItem.asShadow("Если вы отправите сообщение, реакцию или ответ, собеседник всё равно может понять, "
                + "что вы были в чате, а статус «в сети» может ненадолго появиться. Пока прочтение скрыто, "
                + "на других устройствах чат может остаться непрочитанным. Секретные чаты не меняются."));

        items.add(UItem.asHeader("Настройки Telegram"));
        items.add(UItem.asButton(lastSeenRow, "Последнее посещение и время прочтения"));
        items.add(UItem.asShadow("Это настройка самого аккаунта Telegram: она действует на всех устройствах "
                + "и работает, даже когда режим призрака выключен."));

        items.add(UItem.asHeader("Защита"));
        items.add(SettingsHelper.asSwitchCG(screenRow, "Защита экрана", "Запретить скриншоты и превью приложения")
                .setChecked(SafeGramPrivacyConfig.INSTANCE.getSafeGramLocalPrivacyMode()));
        items.add(UItem.asButton(passwordRow, SafeGramGhost.hasPassword() ? "Изменить пароль раздела" : "Задать пароль раздела"));
        if (SafeGramGhost.hasPassword()) {
            items.add(UItem.asButton(removePasswordRow, "Убрать пароль"));
        }
        items.add(UItem.asShadow("Забытый пароль сбрасывается только очисткой данных приложения — "
                + "после этого нужно заново войти в аккаунт."));
    }

    private UItem ghostSwitch(int id, String key, String title, String subtitle, boolean enabled) {
        return SettingsHelper.asSwitchCG(id, title, subtitle)
                .setChecked(SafeGramGhost.get(key))
                .setEnabled(enabled);
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == enabledRow) {
            toggle(SafeGramGhost.ENABLED);
        } else if (item.id == readRow) {
            toggleIfActive(SafeGramGhost.READ);
        } else if (item.id == readOnReplyRow) {
            if (SafeGramGhost.get(SafeGramGhost.READ)) toggleIfActive(SafeGramGhost.READ_ON_REPLY);
        } else if (item.id == offlineAfterSendRow) {
            if (SafeGramGhost.get(SafeGramGhost.ONLINE)) toggleIfActive(SafeGramGhost.OFFLINE_AFTER_SEND);
        } else if (item.id == scheduleRow) {
            if (SafeGramGhost.isEnabled() && SafeGramGhost.get(SafeGramGhost.ONLINE)) {
                SafeGramTweaks.toggle(SafeGramTweaks.GHOST_SCHEDULE);
                updateRows(true);
            }
        } else if (item.id == storiesAskRow) {
            SafeGramTweaks.toggle(SafeGramTweaks.GHOST_STORIES_ASK);
            updateRows(true);
        } else if (item.id == listenedRow) {
            toggleIfActive(SafeGramGhost.LISTENED);
        } else if (item.id == onlineRow) {
            toggleIfActive(SafeGramGhost.ONLINE);
        } else if (item.id == typingRow) {
            toggleIfActive(SafeGramGhost.TYPING);
        } else if (item.id == storiesRow) {
            toggleIfActive(SafeGramGhost.STORIES);
        } else if (item.id == lastSeenRow) {
            presentFragment(new PrivacyControlActivity(ContactsController.PRIVACY_RULES_TYPE_LASTSEEN, true));
        } else if (item.id == screenRow) {
            SafeGramPrivacyConfig.INSTANCE.setSafeGramLocalPrivacyMode(
                    !SafeGramPrivacyConfig.INSTANCE.getSafeGramLocalPrivacyMode());
            LaunchActivity activity = LaunchActivity.instance;
            if (activity != null) activity.refreshSafeGramPrivacyProtection();
            updateRows(true);
        } else if (item.id == passwordRow) {
            if (SafeGramGhost.hasPassword()) {
                checkPassword(this, "Текущий пароль", this::createPassword);
            } else {
                createPassword();
            }
        } else if (item.id == removePasswordRow) {
            checkPassword(this, "Текущий пароль", () -> {
                SafeGramGhost.removePassword();
                updateRows(true);
                info(this, "Пароль убран");
            });
        }
    }

    private void toggle(String key) {
        SafeGramGhost.set(key, !SafeGramGhost.get(key));
        updateRows(true);
    }

    private void toggleIfActive(String key) {
        if (SafeGramGhost.isEnabled()) toggle(key);
    }

    private void createPassword() {
        askPassword(this, "Новый пароль", first -> {
            if (first.length() < MIN_PASSWORD) {
                error(this, "Минимум " + MIN_PASSWORD + " символа");
                return;
            }
            askPassword(this, "Повторите пароль", second -> {
                if (!first.equals(second)) {
                    error(this, "Пароли не совпали");
                } else if (SafeGramGhost.setPassword(first)) {
                    updateRows(true);
                    info(this, "Пароль сохранён");
                } else {
                    error(this, "Не удалось сохранить пароль");
                }
            });
        });
    }

    private static void checkPassword(BaseFragment fragment, String title, Runnable onSuccess) {
        long locked = SafeGramGhost.lockedSeconds();
        if (locked > 0) {
            error(fragment, "Слишком много попыток. Подождите " + locked + " с.");
            return;
        }
        askPassword(fragment, title, password -> {
            if (SafeGramGhost.checkPassword(password)) {
                onSuccess.run();
            } else {
                error(fragment, "Неверный пароль");
            }
        });
    }

    private static void askPassword(BaseFragment fragment, String title, Utilities.Callback<String> callback) {
        Context context = fragment.getContext();
        if (context == null) return;
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 18);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        field.setBackground(Theme.createEditTextDrawable(context, true));
        FrameLayout box = new FrameLayout(context);
        box.addView(field, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, 44, Gravity.TOP, 24, 0, 24, 0));
        AlertDialog.Builder builder = new AlertDialog.Builder(context);
        builder.setTitle(title);
        builder.setView(box);
        builder.setPositiveButton("Готово", (dialog, which) -> callback.run(field.getText().toString()));
        builder.setNegativeButton("Отмена", null);
        fragment.showDialog(builder.create());
        field.requestFocus();
    }

    private static void error(BaseFragment fragment, String text) {
        BulletinFactory.of(fragment).createErrorBulletin(text).show();
    }

    private static void info(BaseFragment fragment, String text) {
        BulletinFactory.of(fragment).createSuccessBulletin(text).show();
    }
}
