package com.safegram.client.preferences.cells;

import static org.telegram.messenger.AndroidUtilities.dp;

import android.app.Dialog;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.R;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.LayoutHelper;

import com.safegram.client.core.configs.SafeGramMessagesConfig;

/** «Предпросмотр» on the message menu settings: tapping the message shows how the menu looks. */
public class SafeGramMenuPreviewCell extends FrameLayout {

    public SafeGramMenuPreviewCell(Context context) {
        super(context);
        setPadding(dp(16), dp(14), dp(16), dp(14));

        final LinearLayout column = new LinearLayout(context);
        column.setOrientation(LinearLayout.VERTICAL);
        addView(column, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        final TextView badge = text(context, "Предпросмотр", 12, Color.WHITE);
        badge.setPadding(dp(8), dp(3), dp(8), dp(3));
        badge.setBackground(rounded(0xFFD6336C, 10));
        column.addView(badge, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.LEFT));

        final View bubble = bubble(context, "Привет! Так выглядит меню сообщения 👋");
        bubble.setOnClickListener(v -> showDemo(context));
        column.addView(bubble, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT, 40, 8, 0, 10));

        final TextView hint = text(context, "Нажмите на сообщение, чтобы открыть меню", 13,
                Theme.getColor(Theme.key_windowBackgroundWhiteGrayText));
        hint.setGravity(Gravity.CENTER);
        column.addView(hint, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));
    }

    private static TextView text(Context context, CharSequence value, int size, int color) {
        final TextView view = new TextView(context);
        view.setText(value);
        view.setTextSize(TypedValue.COMPLEX_UNIT_DIP, size);
        view.setTextColor(color);
        return view;
    }

    private static GradientDrawable rounded(int color, int radius) {
        final GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(color);
        drawable.setCornerRadius(dp(radius));
        return drawable;
    }

    private static View bubble(Context context, String message) {
        final LinearLayout bubble = new LinearLayout(context);
        bubble.setOrientation(LinearLayout.VERTICAL);
        bubble.setPadding(dp(12), dp(8), dp(12), dp(6));
        bubble.setBackground(rounded(Theme.getColor(Theme.key_chat_outBubble), 16));
        final TextView body = text(context, message, 16, Theme.getColor(Theme.key_chat_messageTextOut));
        body.setMaxWidth(dp(240));
        bubble.addView(body);
        bubble.addView(text(context, "12:30 ✓✓", 11, Theme.getColor(Theme.key_chat_outTimeText)),
                LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT));
        return bubble;
    }

    private static void showDemo(Context context) {
        final Dialog dialog = new Dialog(context, android.R.style.Theme_Translucent_NoTitleBar);

        final Bitmap[] snapshot = new Bitmap[1];
        AndroidUtilities.makeGlobalBlurBitmap(bitmap -> snapshot[0] = bitmap, 12);

        final FrameLayout root = new FrameLayout(context);
        root.setOnClickListener(v -> dialog.dismiss());
        if (snapshot[0] != null) {
            root.setBackground(new LayerDrawable(new android.graphics.drawable.Drawable[]{
                    new BitmapDrawable(context.getResources(), snapshot[0]), new ColorDrawable(0x99000000)}));
        } else {
            root.setBackgroundColor(0xDD000000);
        }

        final LinearLayout column = new LinearLayout(context);
        column.setOrientation(LinearLayout.VERTICAL);
        root.addView(column, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT,
                Gravity.CENTER_VERTICAL | Gravity.RIGHT, 16, 0, 16, 0));

        final int panel = Theme.getColor(Theme.key_actionBarDefaultSubmenuBackground);
        final TextView reactions = text(context, "❤️  👍  🔥  🥰  👏  😀", 22, Color.WHITE);
        reactions.setPadding(dp(14), dp(8), dp(14), dp(8));
        reactions.setBackground(rounded(panel, 22));
        column.addView(reactions, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT, 0, 0, 0, 8));

        column.addView(bubble(context, "Привет! Так выглядит меню сообщения 👋"),
                LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT, 0, 0, 0, 8));

        final LinearLayout menu = new LinearLayout(context);
        menu.setOrientation(LinearLayout.VERTICAL);
        menu.setPadding(0, dp(6), 0, dp(6));
        menu.setBackground(rounded(panel, 14));
        column.addView(menu, LayoutHelper.createLinear(220, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT));

        final boolean compact = SafeGramMessagesConfig.INSTANCE.getMsgMenuItemsCompactView();
        final int normal = Theme.getColor(Theme.key_actionBarDefaultSubmenuItem);
        if (!compact) {
            row(context, menu, R.drawable.menu_reply, "Ответить", normal);
            row(context, menu, R.drawable.msg_copy, "Копировать", normal);
        }
        row(context, menu, R.drawable.msg_pin, "Закрепить", normal);
        row(context, menu, R.drawable.msg_saved, "Сохранить", normal);
        if (!compact) {
            row(context, menu, R.drawable.msg_delete, "Удалить", Theme.getColor(Theme.key_text_RedRegular));
        } else {
            final View divider = new View(context);
            divider.setBackgroundColor(Theme.multAlpha(normal, 0.08f));
            menu.addView(divider, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(6)));
            final LinearLayout icons = new LinearLayout(context);
            for (int icon : new int[]{R.drawable.menu_reply, R.drawable.msg_copy, R.drawable.msg_edit, R.drawable.msg_forward}) {
                icons.addView(icon(context, icon, normal), new LinearLayout.LayoutParams(0, dp(44), 1f));
            }
            menu.addView(icons, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)));
        }

        dialog.setContentView(root, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        final Window window = dialog.getWindow();
        if (window != null) {
            window.setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
        }
        dialog.show();
    }

    private static ImageView icon(Context context, int resource, int color) {
        final ImageView view = new ImageView(context);
        view.setScaleType(ImageView.ScaleType.CENTER);
        view.setImageResource(resource);
        view.setColorFilter(new PorterDuffColorFilter(color, PorterDuff.Mode.SRC_IN));
        return view;
    }

    private static void row(Context context, LinearLayout menu, int icon, String title, int color) {
        final LinearLayout row = new LinearLayout(context);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.addView(icon(context, icon, color), new LinearLayout.LayoutParams(dp(56), dp(44)));
        row.addView(text(context, title, 16, color));
        menu.addView(row, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)));
    }
}
