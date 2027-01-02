/* SafeGram: «Варианты поддержки». */
package com.safegram.client.preferences;

import static org.telegram.messenger.AndroidUtilities.dp;

import android.app.Dialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Outline;
import android.graphics.Paint;
import android.graphics.Shader;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.ClickableSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewOutlineProvider;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.R;
import org.telegram.messenger.SafeGramRules;
import org.telegram.messenger.UserObject;
import org.telegram.messenger.browser.Browser;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.AvatarDrawable;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.UItem;
import org.telegram.ui.Components.UniversalAdapter;

import java.util.ArrayList;

import com.safegram.client.donates.SafeGramBadges;
import com.safegram.client.preferences.cells.AboutHeaderView;

public class SafeGramSupportActivity extends BaseCGPreferencesEntry {

    public static final String TERMS_URL = "https://safegram-terms.safegram-official.workers.dev/";
    private static final String OWNER = "scam_beta";
    private static final double PRICE_USD = 5.0;

    private static final int CARD = 0x24FFFFFF;
    private static final int LINE = 0x2EFFFFFF;
    private static final int WHITE = 0xFFFFFFFF;
    private static final int GRAY = 0xB3FFFFFF;
    private static final int LINK = 0xFFC9A6FF;

    private final Theme.ResourcesProvider darkResourcesProvider = new AppIconsPreferencesEntry.DefaultDarkThemeProvider();
    private final Runnable priceRefresh = this::refreshPrice;

    private View content;
    private TextView priceView;

    @Override
    public boolean onFragmentCreate() {
        setResourceProvider(darkResourcesProvider);
        return super.onFragmentCreate();
    }

    @Override
    public Theme.ResourcesProvider getResourceProvider() {
        return darkResourcesProvider;
    }

    @Override
    public int getThemedColor(int key) {
        return key == Theme.key_windowBackgroundGray ? 0xFF552398 : super.getThemedColor(key);
    }

    @Override
    public boolean isLightStatusBar() {
        return false;
    }

    @Override
    protected CharSequence getTitle() {
        return "Варианты поддержки";
    }

    @Override
    public View createView(Context context) {
        content = null;
        View view = super.createView(context);
        listView.setSectionsDrawBackground(false);
        listView.addItemDecoration(new Background(), 0);
        content = createContent(context);
        updateRows(false);
        refreshPrice();
        return view;
    }

    @Override
    protected void fillItems(ArrayList<UItem> items, UniversalAdapter adapter) {
        if (content != null) {
            items.add(UItem.asFullyCustom(content));
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        refreshPrice();
    }

    @Override
    public void onPause() {
        super.onPause();
        AndroidUtilities.cancelRunOnUIThread(priceRefresh);
    }

    @Override
    public void onFragmentDestroy() {
        AndroidUtilities.cancelRunOnUIThread(priceRefresh);
        super.onFragmentDestroy();
    }

    /** The GRAM amount is recalculated once an hour from the rate Telegram itself sends. */
    private void refreshPrice() {
        AndroidUtilities.cancelRunOnUIThread(priceRefresh);
        if (priceView == null) {
            return;
        }
        final SharedPreferences preferences = ApplicationLoader.applicationContext
                .getSharedPreferences("safegram_support", Context.MODE_PRIVATE);
        final long now = System.currentTimeMillis();
        String amount = preferences.getString("gram", null);
        long savedAt = preferences.getLong("time", 0);
        if (amount == null || SafeGramRules.priceExpired(now, savedAt)) {
            final String fresh = SafeGramRules.gramAmount(PRICE_USD, getMessagesController().config.tonUsdRate.get());
            if (fresh != null) {
                amount = fresh;
                savedAt = now;
                preferences.edit().putString("gram", amount).putLong("time", savedAt).apply();
            }
        }
        priceView.setText(amount == null ? "GRAM: курс загружается" : "≈ " + amount + " GRAM");
        // While the rate is unknown, look again soon.
        final long delay = amount == null || SafeGramRules.priceExpired(now, savedAt)
                ? 15_000L : savedAt + SafeGramRules.PRICE_LIFETIME_MS - now;
        AndroidUtilities.runOnUIThread(priceRefresh, Math.max(1_000L, delay));
    }

    private View createContent(Context context) {
        final LinearLayout root = new AboutHeaderView.FullWidthLayout(context);
        root.setPadding(dp(12), dp(4), dp(12), dp(24));

        final ImageView logo = new ImageView(context);
        logo.setImageResource(R.drawable.ic_safegram_launcher_legacy);
        logo.setScaleType(ImageView.ScaleType.CENTER_CROP);
        round(logo, 28);
        logo.setElevation(dp(6));
        root.addView(logo, LayoutHelper.createLinear(112, 112, Gravity.CENTER_HORIZONTAL, 0, 8, 0, 18));

        final TextView question = text(context, "Хотите помочь развитию SafeGram?", 17, WHITE);
        question.setGravity(Gravity.CENTER);
        question.setPadding(dp(16), dp(14), dp(16), dp(14));
        question.setBackground(Theme.createRoundRectDrawable(dp(16), CARD));
        root.addView(question, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        final LinearLayout card = new LinearLayout(context);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(12), dp(14), dp(12), dp(12));
        card.setBackground(Theme.createRoundRectDrawable(dp(16), CARD));
        root.addView(card, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 0, 10, 0, 0));

        final TextView header = bold(text(context, "Поддержите проект и получите бонусы", 16, WHITE));
        header.setGravity(Gravity.CENTER);
        card.addView(header, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 0, 0, 0, 12));

        final LinearLayout table = new LinearLayout(context);
        table.setOrientation(LinearLayout.VERTICAL);
        final GradientDrawable border = new GradientDrawable();
        border.setCornerRadius(dp(12));
        border.setStroke(dp(1), LINE);
        table.setBackground(border);
        card.addView(table, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));

        table.addView(row(context, cell(bold(text(context, "Ценность", 15, WHITE))), cell(text(context, "Подарок", 15, WHITE))));
        table.addView(line(context));

        final LinearLayout price = new LinearLayout(context);
        price.setOrientation(LinearLayout.VERTICAL);
        price.addView(bold(text(context, "$5 / €5 / 500₽", 15, WHITE)));
        priceView = bold(text(context, "", 15, WHITE));
        price.addView(priceView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, 0, 14, 0, 0));
        price.addView(text(context, "курс обновляется раз в час", 12, GRAY),
                LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, 0, 4, 0, 0));

        final SpannableStringBuilder gifts = new SpannableStringBuilder();
        gifts.append("1. ");
        link(gifts, "Значок SafeGram", this::showBadgePreview);
        gifts.append(" рядом с вашим именем.\n2. Компактный вид элементов ");
        link(gifts, "меню сообщения", () -> SafeGramPreferencesNavigator.INSTANCE.createMessageMenu(this));
        gifts.append(".\n3. ");
        link(gifts, "Панель папок", () -> SafeGramPreferencesNavigator.INSTANCE.createFoldersPrefs(this));
        gifts.append(" внизу экрана.");
        table.addView(row(context, cell(price), cell(linked(context, gifts, 15, WHITE))));
        table.addView(line(context));

        final SpannableStringBuilder cheque = new SpannableStringBuilder("Отправьте подтверждение платежа ");
        link(cheque, "@" + OWNER, this::openOwner);
        cheque.append(" для получения значка. Реквизиты для оплаты спрашивайте там же.");
        table.addView(cell(linked(context, cheque, 15, WHITE)));

        final int supporters = SafeGramBadges.supporterCount();
        if (supporters > 0) {
            table.addView(line(context));
            final TextView counter = text(context, SafeGramRules.supporters(supporters), 15, WHITE);
            counter.setGravity(Gravity.CENTER);
            table.addView(cell(counter));
        }

        final TextView free = text(context, "Пункты 2 и 3 уже есть у всех бесплатно. Поддержка не даёт Premium "
                + "и не открывает платных функций.", 13, GRAY);
        root.addView(free, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 10, 12, 10, 0));

        final SpannableStringBuilder terms = new SpannableStringBuilder("Перед донатом, пожалуйста, ознакомьтесь с ");
        link(terms, "Условиями донатов", () -> Browser.openInTelegramBrowser(getContext(), TERMS_URL, null));
        terms.append(". Все донаты добровольные и безвозвратные.");
        root.addView(linked(context, terms, 13, GRAY),
                LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 10, 10, 10, 0));
        return root;
    }

    private void openOwner() {
        getMessagesController().openByUserName(OWNER, this, 1);
    }

    /** How the supporter badge looks next to the user's own name. */
    private void showBadgePreview() {
        final Context context = getContext();
        final TLRPC.User user = getUserConfig().getCurrentUser();
        if (context == null || user == null) {
            return;
        }
        final Dialog dialog = new Dialog(context, R.style.TransparentDialog);

        final LinearLayout pill = new LinearLayout(context);
        pill.setOrientation(LinearLayout.HORIZONTAL);
        pill.setGravity(Gravity.CENTER_VERTICAL);
        pill.setPadding(dp(14), dp(12), dp(18), dp(12));
        pill.setBackground(Theme.createRoundRectDrawable(dp(22), 0xFF1C1C1E));

        final BackupImageView avatar = new BackupImageView(context);
        final AvatarDrawable avatarDrawable = new AvatarDrawable();
        avatarDrawable.setInfo(currentAccount, user);
        avatar.setRoundRadius(dp(24));
        avatar.setForUserOrChat(user, avatarDrawable);
        pill.addView(avatar, LayoutHelper.createLinear(48, 48));

        final TextView name = bold(text(context, UserObject.getUserName(user), 17, WHITE));
        name.setSingleLine(true);
        name.setEllipsize(android.text.TextUtils.TruncateAt.END);
        name.setMaxWidth(dp(190));
        pill.addView(name, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, 12, 0, 8, 0));

        final ImageView badge = new ImageView(context);
        badge.setScaleType(ImageView.ScaleType.FIT_XY);
        badge.setImageDrawable(SafeGramBadges.createDrawable(SafeGramBadges.SUPPORTER));
        pill.addView(badge, LayoutHelper.createLinear(24, 24));

        final FrameLayout screen = new FrameLayout(context);
        screen.addView(pill, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER));
        screen.setOnClickListener(v -> dialog.dismiss());
        dialog.setContentView(screen);

        final Window window = dialog.getWindow();
        if (window != null) {
            window.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT);
            window.setBackgroundDrawable(new ColorDrawable(0));
            window.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
            final WindowManager.LayoutParams params = window.getAttributes();
            params.dimAmount = 0.7f;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                params.flags |= WindowManager.LayoutParams.FLAG_BLUR_BEHIND;
                params.setBlurBehindRadius(dp(20));
            }
            window.setAttributes(params);
        }
        showDialog(dialog);
    }

    private static TextView text(Context context, CharSequence value, int size, int color) {
        final TextView view = new TextView(context);
        view.setText(value);
        view.setTextSize(TypedValue.COMPLEX_UNIT_DIP, size);
        view.setTextColor(color);
        view.setLineSpacing(dp(2), 1f);
        return view;
    }

    private static TextView bold(TextView view) {
        view.setTypeface(AndroidUtilities.bold());
        return view;
    }

    private static TextView linked(Context context, CharSequence value, int size, int color) {
        final TextView view = text(context, value, size, color);
        view.setMovementMethod(LinkMovementMethod.getInstance());
        view.setHighlightColor(0x33FFFFFF);
        return view;
    }

    private static void link(SpannableStringBuilder builder, String label, Runnable onClick) {
        final int start = builder.length();
        builder.append(label);
        builder.setSpan(new ClickableSpan() {
            @Override
            public void onClick(@NonNull View widget) {
                onClick.run();
            }

            @Override
            public void updateDrawState(@NonNull TextPaint paint) {
                paint.setColor(LINK);
                paint.setTypeface(AndroidUtilities.bold());
            }
        }, start, builder.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private static View cell(View child) {
        final FrameLayout cell = new FrameLayout(child.getContext());
        cell.setPadding(dp(12), dp(10), dp(12), dp(10));
        cell.addView(child, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT));
        return cell;
    }

    private static View row(Context context, View left, View right) {
        final LinearLayout row = new LinearLayout(context);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.addView(left, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.46f));
        final View divider = new View(context);
        divider.setBackgroundColor(LINE);
        row.addView(divider, new LinearLayout.LayoutParams(dp(1), LinearLayout.LayoutParams.MATCH_PARENT));
        row.addView(right, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 0.54f));
        return row;
    }

    private static View line(Context context) {
        final View line = new View(context);
        line.setBackgroundColor(LINE);
        line.setLayoutParams(new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(1)));
        return line;
    }

    private static void round(View view, int radius) {
        view.setOutlineProvider(new ViewOutlineProvider() {
            @Override
            public void getOutline(View target, Outline outline) {
                outline.setRoundRect(0, 0, target.getWidth(), target.getHeight(), dp(radius));
            }
        });
        view.setClipToOutline(true);
    }

    /** The violet to black of the avatar behind the whole screen. */
    private static final class Background extends RecyclerView.ItemDecoration {
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.DITHER_FLAG);
        private int height;

        @Override
        public void onDraw(@NonNull Canvas canvas, @NonNull RecyclerView parent, @NonNull RecyclerView.State state) {
            if (height != parent.getHeight()) {
                height = parent.getHeight();
                paint.setShader(new LinearGradient(0, 0, parent.getWidth() * 0.35f, height,
                        new int[]{0xFF552398, 0xFF3A166C, 0xFF210D3E, 0xFF0A0512},
                        new float[]{0f, 0.28f, 0.58f, 1f}, Shader.TileMode.CLAMP));
            }
            canvas.drawRect(0, -height, parent.getWidth(), height * 2f, paint);
        }
    }
}
