package com.safegram.client.preferences;

import android.content.Context;
import androidx.biometric.BiometricPrompt;
import android.text.InputType;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.Toast;

import org.telegram.messenger.SafeGramHidden;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.UserObject;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.EditTextBoldCursor;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;
import java.util.function.Consumer;

import com.safegram.client.core.CGBiometricPrompt;

/** «Скрытые аккаунты». */
public class SafeGramHiddenPreferencesEntry extends BaseCGPreferencesEntry {

    private final int notifyRow = 1;
    private final int backgroundRow = 2;
    private final int codeRow = 3;
    private final int concealRow = 4;
    private final int disableRow = 5;
    private final int fingerprintRow = 6;
    private final int accountRow = 100;

    /** Открывает настройки: в первый раз задаётся код, потом он спрашивается. */
    public static void open(BaseFragment from) {
        if (!SafeGramHidden.hasCode()) {
            ask(from, "Придумайте код для скрытых аккаунтов", true, code -> {
                SafeGramHidden.setCode(code);
                SafeGramHidden.reveal();
                from.presentFragment(new SafeGramHiddenPreferencesEntry());
            });
            return;
        }
        ask(from, "Код скрытых аккаунтов", false, code -> {
            SafeGramHidden.reveal();
            from.presentFragment(new SafeGramHiddenPreferencesEntry());
        });
    }

    /** Выполняет действие после кода; если кода ещё нет, сначала задаётся новый. */
    static void withCode(BaseFragment from, Runnable action) {
        if (!SafeGramHidden.hasCode()) {
            ask(from, "Придумайте код для скрытого", true, code -> {
                SafeGramHidden.setCode(code);
                action.run();
            });
            return;
        }
        ask(from, "Код для скрытого", false, code -> action.run());
    }

    /** Долгое нажатие на «Добавить аккаунт»: показать или снова скрыть. */
    public static void toggleByLongPress(BaseFragment from) {
        if (SafeGramHidden.revealed()) {
            SafeGramHidden.toggle();
            toast(from.getParentActivity(), "Скрытые аккаунты снова скрыты");
            return;
        }
        ask(from, "Код скрытых аккаунтов", false, code -> {
            SafeGramHidden.toggle();
            toast(from.getParentActivity(), "Скрытые аккаунты показаны");
        });
    }

    @Override
    protected CharSequence getTitle() {
        return "Скрытые аккаунты";
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(UItem.asHeader("Какие аккаунты скрывать"));
        for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
            if (UserConfig.getInstance(a).isClientActivated()) {
                items.add(UItem.asCheck(accountRow + a, UserObject.getUserName(UserConfig.getInstance(a).getCurrentUser()))
                        .setChecked(SafeGramHidden.marked(a)));
            }
        }
        items.add(UItem.asShadow("Хотя бы один аккаунт остаётся обычным. Чтобы показать скрытые, удерживайте "
                + "«Добавить аккаунт» в списке аккаунтов и введите код. "
                + "Пока вы в этом разделе, они показаны: чтобы спрятать, нажмите «Скрыть сейчас»."));

        items.add(UItem.asCheck(notifyRow, "Уведомления скрытых аккаунтов").setChecked(SafeGramHidden.notifications()));
        items.add(UItem.asCheck(backgroundRow, "Скрывать через 30 с после сворачивания").setChecked(SafeGramHidden.hideOnBackground()));
        items.add(UItem.asCheck(fingerprintRow, "Открывать отпечатком").setChecked(SafeGramHidden.fingerprint()));
        items.add(UItem.asButton(codeRow, "Сменить код"));
        items.add(UItem.asButton(concealRow, "Скрыть сейчас"));
        UItem disable = UItem.asButton(disableRow, "Отключить скрытые аккаунты");
        disable.red = true;
        items.add(disable);
        items.add(UItem.asShadow("Аккаунт убирается из списков приложения, но его данные остаются на телефоне "
                + "и не шифруются отдельно. Звонки и виджеты могут его выдать."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == notifyRow) {
            SafeGramHidden.setNotifications(!SafeGramHidden.notifications());
        } else if (item.id == backgroundRow) {
            SafeGramHidden.setHideOnBackground(!SafeGramHidden.hideOnBackground());
        } else if (item.id == fingerprintRow) {
            SafeGramHidden.setFingerprint(!SafeGramHidden.fingerprint());
        } else if (item.id == codeRow) {
            ask(this, "Новый код", true, code -> {
                SafeGramHidden.setCode(code);
                toast(getContext(), "Код изменён");
            });
        } else if (item.id == concealRow) {
            SafeGramHidden.conceal();
            finishFragment();
            SafeGramHidden.leaveHidden();
            return;
        } else if (item.id == disableRow) {
            SafeGramHidden.disable();
            finishFragment();
            return;
        } else if (item.id >= accountRow) {
            int account = item.id - accountRow;
            if (!SafeGramHidden.marked(account) && !SafeGramHidden.canHide(account)) {
                toast(getContext(), "Нужен хотя бы один обычный аккаунт. Добавьте второй.");
                return;
            }
            SafeGramHidden.setMarked(account, !SafeGramHidden.marked(account));
        }
        updateRows(true);
    }

    private static void toast(Context context, String text) {
        if (context != null) {
            Toast.makeText(context, text, Toast.LENGTH_LONG).show();
        }
    }

    /**
     * Спрашивает код. Новый вводится дважды, существующий проверяется.
     */
    private static void ask(BaseFragment from, String title, boolean create, Consumer<String> done) {
        Context context = from.getParentActivity();
        if (context == null) return;
        if (!create && SafeGramHidden.fingerprint() && CGBiometricPrompt.hasBiometricEnrolled()) {
            CGBiometricPrompt.callBiometricPrompt(from.getParentActivity(), new CGBiometricPrompt.CGBiometricListener() {
                @Override
                public void onSuccess(BiometricPrompt.AuthenticationResult result) {
                    done.accept(null);
                }

                @Override
                public void onFailed() {
                }

                @Override
                public void onError(int error, CharSequence message) {
                    // Отмена или нет отпечатка: остаётся обычный код.
                    askCode(from, context, title, false, done);
                }
            });
            return;
        }
        askCode(from, context, title, create, done);
    }

    private static void askCode(BaseFragment from, Context context, String title, boolean create, Consumer<String> done) {
        EditTextBoldCursor first = field(context, create ? "Не меньше 4 знаков" : "Код");
        EditTextBoldCursor second = create ? field(context, "Повторите") : null;
        LinearLayout layout = new LinearLayout(context);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.addView(first, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 44, 24, 0, 24, 8));
        if (second != null) {
            layout.addView(second, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 44, 24, 0, 24, 8));
        }
        from.showDialog(new AlertDialog.Builder(context)
                .setTitle(title)
                .setView(layout)
                .setPositiveButton("Готово", (dialog, which) -> {
                    String code = first.getText().toString();
                    if (create) {
                        if (code.length() < 4) {
                            toast(context, "Слишком короткий код");
                            return;
                        }
                        if (!code.equals(second.getText().toString())) {
                            toast(context, "Коды не совпали");
                            return;
                        }
                    } else if (!SafeGramHidden.checkCode(code)) {
                        toast(context, "Неверный код");
                        return;
                    }
                    done.accept(code);
                })
                .setNegativeButton("Отмена", null)
                .create());
    }

    private static EditTextBoldCursor field(Context context, String hint) {
        EditTextBoldCursor field = new EditTextBoldCursor(context);
        field.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        field.setHint(hint);
        field.setTextSize(1, 18);
        field.setSingleLine(true);
        field.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        field.setHintTextColor(Theme.getColor(Theme.key_dialogTextHint));
        field.setCursorColor(Theme.getColor(Theme.key_dialogTextBlack));
        return field;
    }
}
