package com.safegram.client.preferences;

import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;

import org.telegram.messenger.FileLog;
import org.telegram.messenger.SafeGramAutoReply;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

import com.safegram.client.preferences.helpers.SettingsHelper;

/** «Автоответчик»: переключатель и текст ответа для текущего аккаунта. */
public class SafeGramAutoReplyPreferencesEntry extends BaseCGPreferencesEntry {

    private final int enabledRow = 1;
    private final int editRow = 2;
    private final int resetRow = 3;
    private final int batteryRow = 4;

    @Override
    protected CharSequence getTitle() {
        return "Автоответчик";
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(SettingsHelper.asSwitchCG(enabledRow, "Отвечать автоматически", "Отправлять сообщение, если вы не можете ответить")
                .setChecked(SafeGramAutoReply.isEnabled(currentAccount)));
        items.add(UItem.asShadow("Только личные чаты с людьми, не чаще раза в час одному человеку. "
                + "Нет ответа, если чат открыт или вы писали в нём в последние 10 минут."));

        items.add(UItem.asHeader("Работа в фоне"));
        items.add(UItem.asButton(batteryRow, "Настройки батареи приложения"));
        items.add(UItem.asShadow("Пока автоответчик включён, в шторке висит уведомление — не выключайте его. "
                + "Чтобы телефон не усыплял приложение, откройте «Батарея» и выберите «Без ограничений». "
                + "Не работает, если телефон выключен, без интернета или приложение остановлено вручную."));

        items.add(UItem.asHeader("Ответное сообщение"));
        items.add(UItem.asButton(editRow, "Изменить текст"));
        items.add(UItem.asButton(resetRow, "Вернуть стандартный"));
        items.add(UItem.asShadow(SafeGramAutoReply.getText(currentAccount)));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == enabledRow) {
            SafeGramAutoReply.setEnabled(currentAccount, !SafeGramAutoReply.isEnabled(currentAccount));
            updateRows(true);
        } else if (item.id == editRow) {
            edit();
        } else if (item.id == batteryRow) {
            openAppSettings();
        } else if (item.id == resetRow) {
            SafeGramAutoReply.setText(currentAccount, null);
            updateRows(true);
        }
    }

    private void openAppSettings() {
        Context context = getContext();
        if (context == null) return;
        try {
            context.startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                    Uri.parse("package:" + context.getPackageName())));
        } catch (Exception e) {
            FileLog.e(e);
        }
    }

    private void edit() {
        Context context = getContext();
        if (context == null) return;
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        field.setTextSize(1, 16);
        field.setMaxLines(6);
        field.setGravity(Gravity.TOP);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setCursorColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setText(SafeGramAutoReply.getText(currentAccount));
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.addView(field, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 24, 0, 24, 8));
        showDialog(new AlertDialog.Builder(context)
                .setTitle("Ответное сообщение")
                .setView(layout)
                .setPositiveButton("Сохранить", (dialog, which) -> {
                    SafeGramAutoReply.setText(currentAccount, field.getText().toString());
                    updateRows(true);
                })
                .setNegativeButton("Отмена", null)
                .create());
    }
}
