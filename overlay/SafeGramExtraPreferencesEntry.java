package com.safegram.client.preferences;

import android.content.Context;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;

import org.telegram.messenger.SafeGramTemplates;
import org.telegram.messenger.SafeGramTweaks;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;
import java.util.function.Consumer;

import com.safegram.client.preferences.helpers.SettingsHelper;

/** «Ещё функции»: переключатели чатов, шаблоны и скрытый раздел. */
public class SafeGramExtraPreferencesEntry extends BaseCGPreferencesEntry {

    private static final String[] KEYS = {
            SafeGramTweaks.NO_GREETING, SafeGramTweaks.COMMA_MENTION, SafeGramTweaks.NO_TAIL,
            SafeGramTweaks.SILENT, SafeGramTweaks.TITLE_ACCOUNT
    };
    private static final String[][] LABELS = {
            {"Скрыть приветственный стикер", "В пустом чате с человеком"},
            {"Запятая после упоминания", "Когда сообщение начинается с @имени"},
            {"Пузыри без хвостика", "Все сообщения как внутри группы"},
            {"Отправлять без звука", "Все сообщения, пока переключатель включён"},
            {"Имя аккаунта в заголовке", "Вместо названия приложения"}
    };

    private final int switchRow = 100;
    private final int addRow = 1;
    private final int hiddenRow = 2;
    private final int templateRow = 1000;

    @Override
    protected CharSequence getTitle() {
        return "Ещё функции";
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(UItem.asHeader("Чаты"));
        for (int i = 0; i < KEYS.length; i++) {
            items.add(SettingsHelper.asSwitchCG(switchRow + i, LABELS[i][0], LABELS[i][1])
                    .setChecked(SafeGramTweaks.get(KEYS[i])));
        }
        items.add(UItem.asShadow(null));

        items.add(UItem.asHeader("Шаблоны сообщений"));
        ArrayList<String> templates = SafeGramTemplates.list();
        for (int i = 0; i < templates.size(); i++) {
            items.add(UItem.asButton(templateRow + i, templates.get(i).replace('\n', ' ')));
        }
        items.add(UItem.asButton(addRow, "Добавить шаблон"));
        items.add(UItem.asShadow("Вставить шаблон: в чате меню «⋮» → «Шаблоны сообщений». Нажатие здесь удаляет."));

        items.add(UItem.asButton(hiddenRow, "Скрытый раздел"));
        items.add(UItem.asShadow("Чаты, убранные из списка под код."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id >= templateRow) {
            confirmRemove(item.id - templateRow);
        } else if (item.id >= switchRow) {
            SafeGramTweaks.toggle(KEYS[item.id - switchRow]);
            updateRows(true);
        } else if (item.id == addRow) {
            askTemplate(this, text -> {
                SafeGramTemplates.add(text);
                updateRows(true);
            });
        } else if (item.id == hiddenRow) {
            SafeGramHiddenChatsPreferencesEntry.open(this);
        }
    }

    private void confirmRemove(int index) {
        if (getContext() == null) return;
        showDialog(new AlertDialog.Builder(getContext())
                .setTitle("Удалить шаблон?")
                .setPositiveButton("Удалить", (dialog, which) -> {
                    SafeGramTemplates.remove(index);
                    updateRows(true);
                })
                .setNegativeButton("Отмена", null)
                .create());
    }

    /** Список шаблонов из чата: выбранный текст отдаётся в поле ввода. */
    public static void pick(BaseFragment from, Consumer<String> insert) {
        Context context = from.getParentActivity();
        if (context == null) return;
        ArrayList<String> templates = SafeGramTemplates.list();
        ArrayList<CharSequence> names = new ArrayList<>();
        for (String text : templates) {
            names.add(text.length() > 60 ? text.substring(0, 60) + "…" : text);
        }
        names.add("➕ Новый шаблон");
        from.showDialog(new AlertDialog.Builder(context)
                .setTitle("Шаблоны сообщений")
                .setItems(names.toArray(new CharSequence[0]), (dialog, which) -> {
                    if (which < templates.size()) {
                        insert.accept(templates.get(which));
                    } else {
                        askTemplate(from, SafeGramTemplates::add);
                    }
                })
                .create());
    }

    private static void askTemplate(BaseFragment from, Consumer<String> done) {
        Context context = from.getParentActivity();
        if (context == null) return;
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        field.setTextSize(1, 16);
        field.setMaxLines(6);
        field.setGravity(Gravity.TOP);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setCursorColor(Theme.getColor(Theme.key_dialogTextBlack));
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.addView(field, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 24, 0, 24, 8));
        from.showDialog(new AlertDialog.Builder(context)
                .setTitle("Новый шаблон")
                .setView(layout)
                .setPositiveButton("Сохранить", (dialog, which) -> done.accept(field.getText().toString()))
                .setNegativeButton("Отмена", null)
                .create());
    }
}
