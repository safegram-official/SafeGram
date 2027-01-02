/**
 * This is the source code of Cherrygram for Android.
 *
 * We do not and cannot prevent the use of our code,
 * but be respectful and credit the original author.
 *
 * Copyright github.com/arsLan4k1390, 2022-2026.
 *
 * Licensed under the GNU GPL v. 3 or later, with the additional terms
 * in ADDITIONAL_TERMS.md at the root of the repository.
 */

package com.safegram.client.preferences;

import static org.telegram.messenger.LocaleController.getString;

import android.os.Build;
import android.view.View;

import org.telegram.messenger.R;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

import com.safegram.client.chats.CGMessageMenuInjector;
import com.safegram.client.core.configs.SafeGramMessagesConfig;
import com.safegram.client.core.firebase.FirebaseAnalyticsHelper;
import com.safegram.client.core.helpers.DeeplinkHelper;
import com.safegram.client.preferences.cells.SafeGramMenuPreviewCell;
import com.safegram.client.preferences.helpers.SettingsHelper;

public class MessageMenuPreferencesEntry extends BaseCGPreferencesEntry {

    private final int iosMenuRow = 1;
    private final int systemBlurRow = 2;
    private final int longPressRow = 3;
    private final int wholeAlbumRow = 5;
    private final int keyboardRow = 6;
    private final int itemsRow = 7;
    private final int compactRow = 8;
    private final int previewRow = 9;

    private SafeGramMenuPreviewCell preview;

    @Override
    protected CharSequence getTitle() {
        FirebaseAnalyticsHelper.INSTANCE.trackEventWithEmptyBundle("message_menu_preferences_screen");
        return getString(R.string.CP_MessageMenu);
    }

    @Override
    protected String getKey() {
        return DeeplinkHelper.DeepLinksRepo.CG_Message_Menu;
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        if (preview == null) {
            preview = new SafeGramMenuPreviewCell(getContext());
        }
        items.add(SettingsHelper.asCustomWithBackground(previewRow, preview));
        items.add(UItem.asShadow(null));

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            final boolean ios = SafeGramMessagesConfig.INSTANCE.getBlurMessageMenuBackground();
            items.add(UItem.asHeader("Внешний вид"));
            items.add(SettingsHelper.asSwitchCG(iosMenuRow, "Меню сообщений в стиле iOS",
                            "Размывает чат, поднимает сообщение к центру и показывает реакции над ним, а меню под ним. Не работает на планшетах.")
                    .setChecked(ios)
                    .slug("iosMsgMenu"));
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                items.add(SettingsHelper.asSwitchCG(systemBlurRow, "Системный блюр",
                                "Для размытия фона используется встроенное в Android размытие.")
                        .setChecked(SafeGramMessagesConfig.INSTANCE.getMsgMenuNativeBlur())
                        .setEnabled(ios)
                        .slug("nativeBlur"));
            }
            items.add(UItem.asShadow(null));
            items.add(SettingsHelper.asSwitchCG(longPressRow, "Меню по долгому нажатию",
                            "Как в iOS: зажмите сообщение, доведите палец до действия и отпустите. Обычное нажатие тоже открывает меню.")
                    .setChecked(SafeGramMessagesConfig.INSTANCE.getMsgMenuOpenByLongPress())
                    .setEnabled(ios)
                    .slug("openByLongPress"));
            items.add(SettingsHelper.asSwitchCG(wholeAlbumRow, "Показывать альбом целиком",
                            "В меню стиля iOS альбом поднимается к центру весь, если помещается на экране.")
                    .setChecked(SafeGramMessagesConfig.INSTANCE.getMsgMenuShowWholeAlbum())
                    .setEnabled(ios)
                    .slug("showWholeAlbum"));
            items.add(SettingsHelper.asSwitchCG(keyboardRow, "Запоминать состояние клавиатуры",
                            "Если клавиатура была открыта, она вернётся после закрытия меню.")
                    .setChecked(SafeGramMessagesConfig.INSTANCE.getRememberKeyboardState())
                    .setEnabled(ios)
                    .slug("rememberKbdState"));
            items.add(UItem.asShadow(null));
        }

        items.add(UItem.asHeader("Прочее"));
        items.add(UItem.asButton(itemsRow, R.drawable.msg_list, getString(R.string.CP_MessageMenuItems))
                .slug("menuItems"));
        items.add(SettingsHelper.asSwitchCG(compactRow, "Компактная компоновка меню",
                        "Основные действия показываются рядом значков внизу меню. Точка у значка означает второе действие: зажмите значок.")
                .setChecked(SafeGramMessagesConfig.INSTANCE.getMsgMenuItemsCompactView())
                .slug("compactMsgMenu"));
        items.add(UItem.asShadow(null));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        final SafeGramMessagesConfig config = SafeGramMessagesConfig.INSTANCE;
        if (item.id == itemsRow) {
            CGMessageMenuInjector.INSTANCE.showMessageMenuItemsConfigurator(this);
            return;
        }
        final var holder = listView.findViewHolderForAdapterPosition(position);
        if (holder == null || !listView.adapter.isEnabled(holder)) {
            return;
        }
        if (item.id == iosMenuRow) {
            config.setBlurMessageMenuBackground(!config.getBlurMessageMenuBackground());
            SettingsHelper.updateCheckState(view, config.getBlurMessageMenuBackground());
            updateRows(true);
        } else if (item.id == systemBlurRow) {
            config.setMsgMenuNativeBlur(!config.getMsgMenuNativeBlur());
            SettingsHelper.updateCheckState(view, config.getMsgMenuNativeBlur());
        } else if (item.id == longPressRow) {
            config.setMsgMenuOpenByLongPress(!config.getMsgMenuOpenByLongPress());
            SettingsHelper.updateCheckState(view, config.getMsgMenuOpenByLongPress());
        } else if (item.id == wholeAlbumRow) {
            config.setMsgMenuShowWholeAlbum(!config.getMsgMenuShowWholeAlbum());
            SettingsHelper.updateCheckState(view, config.getMsgMenuShowWholeAlbum());
        } else if (item.id == keyboardRow) {
            config.setRememberKeyboardState(!config.getRememberKeyboardState());
            SettingsHelper.updateCheckState(view, config.getRememberKeyboardState());
        } else if (item.id == compactRow) {
            config.setMsgMenuItemsCompactView(!config.getMsgMenuItemsCompactView());
            SettingsHelper.updateCheckState(view, config.getMsgMenuItemsCompactView());
        }
    }
}
