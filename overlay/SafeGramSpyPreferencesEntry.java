package com.safegram.client.preferences;

import android.view.View;

import org.telegram.messenger.SafeGramDeletedMessages;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

import com.safegram.client.core.configs.SafeGramAppearanceConfig;
import com.safegram.client.preferences.helpers.SettingsHelper;

/** «Шпион»: что SafeGram сохраняет у себя после удаления или правки. */
public class SafeGramSpyPreferencesEntry extends BaseCGPreferencesEntry {

    private final int deletedRow = 1;
    private final int deletedSettingsRow = 2;
    private final int editedRow = 3;

    @Override
    protected CharSequence getTitle() {
        return "Шпион";
    }

    @Override
    public void onResume() {
        super.onResume();
        SafeGramDeletedMessages.onEnabledChanged = () -> updateRows(true);
        updateRows(false);
    }

    @Override
    public void onFragmentDestroy() {
        SafeGramDeletedMessages.onEnabledChanged = null;
        super.onFragmentDestroy();
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(UItem.asHeader("Удалённые сообщения"));
        items.add(SettingsHelper.asSwitchCG(deletedRow, "Сохранять удалённые", "Оставлять в чате то, что удалили")
                .setChecked(SafeGramDeletedMessages.isEnabled()));
        items.add(UItem.asButton(deletedSettingsRow, "Пометка, срок хранения и история"));
        items.add(UItem.asShadow("Сообщения хранятся только на этом телефоне."));

        items.add(UItem.asHeader("Изменённые сообщения"));
        items.add(SettingsHelper.asSwitchCG(editedRow, "История изменений", "Хранить прежний текст сообщения")
                .setChecked(SafeGramAppearanceConfig.INSTANCE.getEditedMessageHistoryEnabled()));
        items.add(UItem.asShadow("Прежние версии сохраняются, только пока переключатель включён."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == deletedRow) {
            SafeGramDeletedMessages.setEnabled(!SafeGramDeletedMessages.isEnabled());
            updateRows(true);
        } else if (item.id == deletedSettingsRow) {
            SafeGramDeletedMessages.showSettings(this);
        } else if (item.id == editedRow) {
            SafeGramAppearanceConfig.INSTANCE.setEditedMessageHistoryEnabled(
                    !SafeGramAppearanceConfig.INSTANCE.getEditedMessageHistoryEnabled());
            updateRows(true);
        }
    }
}
