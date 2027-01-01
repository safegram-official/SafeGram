package com.safegram.client.preferences;

import android.content.Context;
import android.view.View;

import org.telegram.messenger.SafeGramVoice;
import org.telegram.messenger.SafeGramVoiceDsp;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

/** «Изменение голоса» для голосовых сообщений и кружков. */
public class SafeGramVoicePreferencesEntry extends BaseCGPreferencesEntry {

    private final int messageRow = 1;
    private final int videoRow = 2;

    @Override
    protected CharSequence getTitle() {
        return "Изменение голоса";
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        items.add(UItem.asButton(messageRow, "Голосовые сообщения",
                SafeGramVoiceDsp.NAMES[SafeGramVoice.effect(SafeGramVoice.MESSAGE)]));
        items.add(UItem.asButton(videoRow, "Кружки",
                SafeGramVoiceDsp.NAMES[SafeGramVoice.effect(SafeGramVoice.VIDEO)]));
        items.add(UItem.asShadow("Эффект накладывается во время записи: отменить его в записанном сообщении нельзя. "
                + "В звонках голос не меняется."));
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        if (item.id == messageRow) {
            choose(SafeGramVoice.MESSAGE, "Голосовые сообщения");
        } else if (item.id == videoRow) {
            choose(SafeGramVoice.VIDEO, "Кружки");
        }
    }

    private void choose(int kind, String title) {
        Context context = getContext();
        if (context == null) return;
        ArrayList<CharSequence> names = new ArrayList<>();
        ArrayList<Integer> effects = new ArrayList<>();
        for (int effect = 0; effect < SafeGramVoiceDsp.NAMES.length; effect++) {
            // В кружках ускорение разошлось бы с картинкой.
            if (kind == SafeGramVoice.VIDEO && effect == SafeGramVoiceDsp.SPEED) continue;
            names.add(SafeGramVoiceDsp.NAMES[effect]);
            effects.add(effect);
        }
        showDialog(new AlertDialog.Builder(context)
                .setTitle(title)
                .setItems(names.toArray(new CharSequence[0]), (dialog, which) -> {
                    SafeGramVoice.setEffect(kind, effects.get(which));
                    updateRows(true);
                })
                .create());
    }
}
