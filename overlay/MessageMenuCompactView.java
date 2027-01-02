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

package com.safegram.client.chats.ui;

import static org.telegram.messenger.AndroidUtilities.dp;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
import android.graphics.RectF;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.widget.ImageView;
import android.widget.LinearLayout;

import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.R;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.ChatActivity;

import com.safegram.client.chats.helpers.ChatActivityHelper;
import com.safegram.client.core.configs.SafeGramMessagesConfig;

/**
 * «Компактная компоновка меню»: the main actions as a row of icons under the list.
 * An icon with a dot has a second action, performed by holding it. SafeGram's own
 * implementation: the public Cherrygram source ships this view empty.
 */
@SuppressLint("ViewConstructor")
public class MessageMenuCompactView extends LinearLayout {

    public MessageMenuCompactView(
            ChatActivity chatActivity, MessageObject messageObject, int optionsSize,
            boolean allowReply, boolean allowReplyDirectly, boolean allowEdit, boolean allowForward,
            boolean allowCopy, boolean allowCopyPhoto, boolean allowCopyLink, boolean allowDelete
    ) {
        super(chatActivity.getContext());
        setOrientation(VERTICAL);

        final Theme.ResourcesProvider provider = chatActivity.getResourceProvider();
        final int textColor = Theme.getColor(Theme.key_actionBarDefaultSubmenuItem, provider);

        final View divider = new View(getContext());
        divider.setBackgroundColor(Theme.multAlpha(textColor, 0.08f));
        addView(divider, new LayoutParams(LayoutParams.MATCH_PARENT, dp(6)));

        final LinearLayout row = new LinearLayout(getContext());
        row.setOrientation(HORIZONTAL);
        row.setMinimumWidth(dp(200));
        addView(row, new LayoutParams(LayoutParams.MATCH_PARENT, dp(48)));

        if (allowReply && SafeGramMessagesConfig.INSTANCE.getShowReply()) {
            final boolean directly = allowReplyDirectly && SafeGramMessagesConfig.INSTANCE.getShowReplyDirectly();
            add(row, chatActivity, R.drawable.menu_reply, R.string.Reply, ChatActivity.OPTION_REPLY,
                    directly ? ChatActivityHelper.OPTION_REPLY_DIRECTLY : 0, false);
        }

        final boolean photo = allowCopyPhoto && SafeGramMessagesConfig.INSTANCE.getShowCopyPhoto();
        int copy = 0;
        int copyHold = 0;
        if (allowCopy) {
            copy = ChatActivity.OPTION_COPY;
            copyHold = photo ? ChatActivityHelper.OPTION_COPY_PHOTO : allowCopyLink ? ChatActivity.OPTION_COPY_LINK : 0;
        } else if (photo) {
            copy = ChatActivityHelper.OPTION_COPY_PHOTO;
            copyHold = allowCopyLink ? ChatActivity.OPTION_COPY_LINK : 0;
        } else if (allowCopyLink) {
            copy = ChatActivity.OPTION_COPY_LINK;
        }
        if (copy != 0) {
            add(row, chatActivity, R.drawable.msg_copy, R.string.Copy, copy, copyHold, false);
        }

        if (allowEdit) {
            add(row, chatActivity, R.drawable.msg_edit, R.string.Edit, ChatActivity.OPTION_EDIT, 0, false);
        } else if (allowDelete) {
            add(row, chatActivity, R.drawable.msg_delete, R.string.Delete, ChatActivity.OPTION_DELETE, 0, true);
        }

        if (allowForward) {
            final boolean forward = SafeGramMessagesConfig.INSTANCE.getShowForward();
            final boolean anonymous = SafeGramMessagesConfig.INSTANCE.getShowForwardWoAuthorship();
            if (forward) {
                add(row, chatActivity, R.drawable.msg_forward, R.string.Forward, ChatActivity.OPTION_FORWARD,
                        ChatActivityHelper.OPTION_FORWARD_WO_AUTHOR, false);
            } else if (anonymous) {
                add(row, chatActivity, R.drawable.msg_forward, R.string.Forward,
                        ChatActivityHelper.OPTION_FORWARD_WO_AUTHOR, 0, false);
            }
        }

        if (row.getChildCount() == 0) {
            setVisibility(GONE);
        }
    }

    private void add(LinearLayout row, ChatActivity chatActivity, int icon, int title, int option, int holdOption, boolean red) {
        final Theme.ResourcesProvider provider = chatActivity.getResourceProvider();
        final int color = Theme.getColor(red ? Theme.key_text_RedRegular : Theme.key_actionBarDefaultSubmenuItemIcon, provider);
        final Button button = new Button(getContext(), color,
                holdOption == 0 ? null : () -> chatActivity.processSelectedOption(holdOption));
        button.setImageResource(icon);
        button.setColorFilter(new PorterDuffColorFilter(color, PorterDuff.Mode.SRC_IN));
        button.setContentDescription(LocaleController.getString(title));
        button.setBackground(Theme.createSelectorDrawable(Theme.multAlpha(color, 0.16f), 1));
        button.setOnClickListener(v -> chatActivity.processSelectedOption(option));
        row.addView(button, new LayoutParams(0, dp(48), 1f));
    }

    public static boolean allowCompactStyle() {
        return SafeGramMessagesConfig.INSTANCE.getMsgMenuItemsCompactView();
    }

    /** One icon; holding it fills a ring and performs the second action. */
    public static class Button extends ImageView {

        private final Runnable holdAction;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF ring = new RectF();
        private ValueAnimator animator;
        private float progress;
        private boolean held;

        Button(Context context, int color, Runnable holdAction) {
            super(context);
            this.holdAction = holdAction;
            paint.setColor(color);
            setScaleType(ScaleType.CENTER);
            setClickable(true);
        }

        @Override
        public void setPressed(boolean pressed) {
            final boolean changed = pressed != isPressed();
            super.setPressed(pressed);
            if (!changed || holdAction == null) return;
            if (animator != null) {
                animator.removeAllListeners();
                animator.cancel();
                animator = null;
            }
            progress = 0;
            if (pressed && !held) {
                animator = ValueAnimator.ofFloat(0f, 1f);
                animator.setDuration(550);
                animator.addUpdateListener(a -> {
                    progress = (float) a.getAnimatedValue();
                    invalidate();
                });
                animator.addListener(new AnimatorListenerAdapter() {
                    @Override
                    public void onAnimationEnd(Animator animation) {
                        if (!isPressed() || !isAttachedToWindow()) return;
                        held = true;
                        performHapticFeedback(HapticFeedbackConstants.LONG_PRESS, HapticFeedbackConstants.FLAG_IGNORE_VIEW_SETTING);
                        holdAction.run();
                    }
                });
                animator.start();
            }
            invalidate();
        }

        @Override
        public boolean performClick() {
            // the second action already happened: releasing must not run the first one too
            if (held) return true;
            return super.performClick();
        }

        @Override
        protected void onDetachedFromWindow() {
            if (animator != null) {
                animator.removeAllListeners();
                animator.cancel();
                animator = null;
            }
            super.onDetachedFromWindow();
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            if (holdAction == null) return;
            final float cx = getWidth() / 2f;
            final float cy = getHeight() / 2f;
            paint.setStyle(Paint.Style.FILL);
            canvas.drawCircle(cx + dp(12), cy + dp(11), dp(1.7f), paint);
            if (progress > 0) {
                paint.setStyle(Paint.Style.STROKE);
                paint.setStrokeWidth(dp(2));
                ring.set(cx - dp(19), cy - dp(19), cx + dp(19), cy + dp(19));
                canvas.drawArc(ring, -90, 360 * progress, false, paint);
            }
        }
    }
}
