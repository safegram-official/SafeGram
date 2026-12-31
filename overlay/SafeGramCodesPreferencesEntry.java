package com.safegram.client.preferences;

import android.content.Context;
import android.text.InputType;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.Toast;

import org.telegram.messenger.SafeGramCodes;
import org.telegram.messenger.SharedConfig;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.UserObject;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;
import org.telegram.ui.PasscodeActivity;

import java.util.ArrayList;
import java.util.function.Consumer;

/** Коды для экрана блокировки: по аккаунтам и тревожный. */
public class SafeGramCodesPreferencesEntry extends BaseCGPreferencesEntry {

    private final int passcodeRow = 1;
    private final int panicRow = 2;
    private final int panicOffRow = 3;
    private final int accountRow = 100;

    /** Чтобы чужие руки не поставили свой код, сначала спрашивается основной код-пароль. */
    public static void open(BaseFragment from) {
        if (from.getParentActivity() == null) return;
        if (SharedConfig.passcodeHash.isEmpty()) {
            from.presentFragment(new SafeGramCodesPreferencesEntry());
            return;
        }
        Context context = from.getParentActivity();
        EditTextBoldCursor field = field(context, "Код-пароль приложения");
        LinearLayout layout = box(context, field);
        from.showDialog(new AlertDialog.Builder(context)
                .setTitle("Введите код-пароль")
                .setView(layout)
                .setPositiveButton("Дальше", (dialog, which) -> {
                    if (SharedConfig.checkPasscode(field.getText().toString())) {
                        from.presentFragment(new SafeGramCodesPreferencesEntry());
                    } else {
                        Toast.makeText(context, "Неверный код-пароль", Toast.LENGTH_SHORT).show();
                    }
                })
                .setNegativeButton("Отмена", null)
                .create());
    }

    @Override
    protected CharSequence getTitle() {
        return "Коды-пароли";
    }

    @Override
    public void onResume() {
        super.onResume();
        updateRows(false);
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        if (SharedConfig.passcodeHash.isEmpty()) {
            items.add(UItem.asButton(passcodeRow, "Включить код-пароль"));
            items.add(UItem.asShadow("Дополнительные коды вводятся на экране блокировки. Сначала включите основной код-пароль."));
            return;
        }
        items.add(UItem.asHeader("Код-пароль аккаунта"));
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated()) {
                items.add(UItem.asButton(accountRow + a, UserObject.getUserName(UserConfig.getInstance(a).getCurrentUser()),
                        SafeGramCodes.hasAccountCode(a) ? "Задан" : "Нет"));
            }
        }
        items.add(UItem.asShadow("Введите код аккаунта на экране блокировки — приложение откроется сразу в нём."));

        items.add(UItem.asHeader("Тревожный код"));
        items.add(UItem.asButton(panicRow, SafeGramCodes.hasPanicCode() ? "Изменить тревожный код" : "Задать тревожный код"));
        if (SafeGramCodes.hasPanicCode()) {
            UItem off = UItem.asButton(panicOffRow, "Отключить тревожный код");
            off.red = true;
            items.add(off);
        }
        items.add(UItem.asShadow("Этот код на экране блокировки выходит из всех аккаунтов на телефоне. "
                + "Отменить нельзя. Без интернета сеанс может остаться в списке устройств, "
                + "а скачанные файлы остаются в памяти телефона."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == passcodeRow) {
            presentFragment(PasscodeActivity.determineOpenFragment());
        } else if (item.id == panicRow) {
            ask("Тревожный код", code -> SafeGramCodes.setPanicCode(code));
        } else if (item.id == panicOffRow) {
            SafeGramCodes.setPanicCode(null);
            updateRows(true);
        } else if (item.id >= accountRow) {
            int account = item.id - accountRow;
            if (!SafeGramCodes.hasAccountCode(account)) {
                ask("Код аккаунта", code -> SafeGramCodes.setAccountCode(account, code));
                return;
            }
            showDialog(new AlertDialog.Builder(getContext())
                    .setTitle("Код аккаунта")
                    .setItems(new CharSequence[]{"Изменить", "Удалить"}, (dialog, which) -> {
                        if (which == 0) {
                            ask("Код аккаунта", code -> SafeGramCodes.setAccountCode(account, code));
                        } else {
                            SafeGramCodes.setAccountCode(account, null);
                            updateRows(true);
                        }
                    })
                    .create());
        }
    }

    private void ask(String title, Consumer<String> save) {
        Context context = getContext();
        if (context == null) return;
        boolean pin = SharedConfig.passcodeType == SharedConfig.PASSCODE_TYPE_PIN;
        EditTextBoldCursor first = field(context, pin ? "4 цифры" : "Не меньше 4 знаков");
        EditTextBoldCursor second = field(context, "Повторите");
        showDialog(new AlertDialog.Builder(context)
                .setTitle(title)
                .setView(box(context, first, second))
                .setPositiveButton("Сохранить", (dialog, which) -> {
                    String code = first.getText().toString();
                    String problem = null;
                    if (pin ? !code.matches("\\d{4}") : code.length() < 4) {
                        problem = pin ? "Нужно ровно 4 цифры" : "Слишком короткий код";
                    } else if (!code.equals(second.getText().toString())) {
                        problem = "Коды не совпали";
                    } else if (SharedConfig.checkPasscode(code) || SafeGramCodes.match(code) != SafeGramCodes.NONE) {
                        problem = "Такой код уже занят";
                    }
                    if (problem != null) {
                        Toast.makeText(context, problem, Toast.LENGTH_LONG).show();
                        return;
                    }
                    save.accept(code);
                    updateRows(true);
                })
                .setNegativeButton("Отмена", null)
                .create());
    }

    private static EditTextBoldCursor field(Context context, String hint) {
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setInputType(SharedConfig.passcodeType == SharedConfig.PASSCODE_TYPE_PIN
                ? InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD
                : InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        field.setHint(hint);
        field.setTextSize(1, 18);
        field.setSingleLine(true);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setHintTextColor(Theme.getColor(Theme.key_dialogTextHint));
        field.setCursorColor(Theme.getColor(Theme.key_dialogTextBlack));
        return field;
    }

    private static LinearLayout box(Context context, View... fields) {
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        for (View view : fields) {
            layout.addView(view, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 44, 24, 0, 24, 8));
        }
        return layout;
    }
}
