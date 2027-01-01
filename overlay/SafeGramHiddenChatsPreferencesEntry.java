package com.safegram.client.preferences;

import android.os.Bundle;
import android.view.View;

import org.telegram.messenger.MessagesController;
import org.telegram.messenger.SafeGramHidden;
import org.telegram.messenger.SafeGramHiddenChats;
import org.telegram.messenger.UserObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

/** «Скрытый раздел»: список спрятанных чатов. */
public class SafeGramHiddenChatsPreferencesEntry extends BaseCGPreferencesEntry {

    private ArrayList<Long> chats = new ArrayList<>();

    /** Раздел открывается только по коду скрытых аккаунтов. */
    public static void open(BaseFragment from) {
        SafeGramHiddenPreferencesEntry.withCode(from,
                () -> from.presentFragment(new SafeGramHiddenChatsPreferencesEntry()));
    }

    /** Из меню чата: прячет его или, по коду, возвращает. */
    public static void toggle(BaseFragment from, long dialogId) {
        int account = from.getCurrentAccount();
        boolean hidden = SafeGramHiddenChats.isHidden(account, dialogId);
        SafeGramHiddenPreferencesEntry.withCode(from, () -> {
            SafeGramHiddenChats.set(account, dialogId, !hidden);
            if (!hidden) {
                from.finishFragment();
            }
        });
    }

    @Override
    protected CharSequence getTitle() {
        return "Скрытый раздел";
    }

    @Override
    public void onResume() {
        super.onResume();
        updateRows(false);
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        chats = SafeGramHiddenChats.list(currentAccount);
        for (int i = 0; i < chats.size(); i++) {
            items.add(UItem.asButton(i + 1, name(chats.get(i))));
        }
        items.add(UItem.asShadow((chats.isEmpty()
                ? "Здесь пусто. Чтобы спрятать чат, откройте его и выберите в меню «⋮» пункт «Скрытый раздел». "
                : "")
                + "Скрытые чаты убраны из списка и не присылают уведомлений, но видны в поиске, "
                + "в «Поделиться» и на других устройствах."));
    }

    private String name(long dialogId) {
        MessagesController controller = MessagesController.getInstance(currentAccount);
        if (dialogId > 0) {
            TLRPC.User user = controller.getUser(dialogId);
            if (user != null) return UserObject.getUserName(user);
        } else {
            TLRPC.Chat chat = controller.getChat(-dialogId);
            if (chat != null) return chat.title;
        }
        return "Чат " + dialogId;
    }

    @Override
    protected void onClick(UItem item, View view, int position, float x, float y) {
        int index = item.id - 1;
        if (index < 0 || index >= chats.size() || getContext() == null) return;
        long dialogId = chats.get(index);
        showDialog(new AlertDialog.Builder(getContext())
                .setTitle(name(dialogId))
                .setItems(new CharSequence[]{"Открыть", "Вернуть в список чатов"}, (dialog, which) -> {
                    if (which == 0) {
                        Bundle args = new Bundle();
                        args.putLong(dialogId > 0 ? "user_id" : "chat_id", Math.abs(dialogId));
                        presentFragment(new ChatActivity(args));
                    } else {
                        SafeGramHiddenChats.set(currentAccount, dialogId, false);
                        updateRows(true);
                    }
                })
                .create());
    }
}
