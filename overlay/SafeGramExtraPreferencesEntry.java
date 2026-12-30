package com.safegram.client.preferences;

import android.view.View;

import org.telegram.messenger.SafeGramSendTools;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

import com.safegram.client.preferences.helpers.SettingsHelper;

public class SafeGramExtraPreferencesEntry extends BaseCGPreferencesEntry {

    private final int stickerRow = 1;
    private final int gifRow = 2;
    private final int metadataRow = 3;

    @Override
    protected CharSequence getTitle() {
        return "Отправка и файлы";
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(UItem.asHeader("Подтверждение отправки"));
        items.add(SettingsHelper.asSwitchCG(stickerRow, "Стикеры", "Спрашивать перед отправкой")
                .setChecked(SafeGramSendTools.get(SafeGramSendTools.CONFIRM_STICKER)));
        items.add(SettingsHelper.asSwitchCG(gifRow, "GIF", "Спрашивать перед отправкой")
                .setChecked(SafeGramSendTools.get(SafeGramSendTools.CONFIRM_GIF)));
        items.add(UItem.asShadow("Защищает от случайного нажатия."));

        items.add(UItem.asHeader("Приватность файлов"));
        items.add(SettingsHelper.asSwitchCG(metadataRow, "Убирать данные из фото", "Геолокация, модель телефона, дата")
                .setChecked(SafeGramSendTools.get(SafeGramSendTools.STRIP_METADATA)));
        items.add(UItem.asShadow("Действует на фото JPEG, которые вы отправляете файлом. "
                + "Видео, PNG, HEIC и другие файлы не меняются."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == stickerRow) {
            toggle(SafeGramSendTools.CONFIRM_STICKER);
        } else if (item.id == gifRow) {
            toggle(SafeGramSendTools.CONFIRM_GIF);
        } else if (item.id == metadataRow) {
            toggle(SafeGramSendTools.STRIP_METADATA);
        }
    }

    private void toggle(String key) {
        SafeGramSendTools.set(key, !SafeGramSendTools.get(key));
        updateRows(true);
    }
}
