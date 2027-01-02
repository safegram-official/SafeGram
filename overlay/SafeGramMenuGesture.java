package com.safegram.client.chats.ui;

import android.graphics.Rect;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.ui.ActionBar.ActionBarMenuSubItem;

/**
 * «Зажать и довести»: after a long press opened the menu, the same finger slides to an action
 * and releasing it performs the action. The chat list keeps receiving the gesture, so the
 * items are found by their position on screen.
 */
public final class SafeGramMenuGesture {

    public interface MenuProvider {
        View get();
    }

    private MenuProvider menu;
    private View target;
    private float startX, startY;
    private boolean started, moved, cancelPending;

    public void start(MenuProvider provider) {
        release();
        menu = provider;
        started = false;
        moved = false;
        cancelPending = true;
    }

    public boolean onTouch(MotionEvent event) {
        if (menu == null) return false;
        final int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            release();
            cancelPending = false;
            return false;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            if (!started) {
                started = true;
                startX = event.getRawX();
                startY = event.getRawY();
            }
            final int slop = ViewConfiguration.get(ApplicationLoader.applicationContext).getScaledTouchSlop();
            if (!moved && Math.hypot(event.getRawX() - startX, event.getRawY() - startY) > slop) {
                moved = true;
            }
            if (moved) {
                final View root = menu.get();
                hover(root == null ? null : find(root, (int) event.getRawX(), (int) event.getRawY()));
            }
        } else if (action == MotionEvent.ACTION_UP) {
            final View chosen = target;
            release();
            if (chosen != null && chosen.isAttachedToWindow()) {
                chosen.performClick();
            }
        } else if (action == MotionEvent.ACTION_CANCEL || action == MotionEvent.ACTION_POINTER_DOWN) {
            release();
        }
        return true;
    }

    /** True once per gesture: the list must forget the press that opened the menu. */
    public boolean takeCancel() {
        final boolean result = cancelPending;
        cancelPending = false;
        return result;
    }

    private void release() {
        hover(null);
        menu = null;
    }

    private void hover(View view) {
        if (view == target) return;
        if (target != null) target.setPressed(false);
        target = view;
        if (view != null) {
            view.setPressed(true);
            view.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP, HapticFeedbackConstants.FLAG_IGNORE_VIEW_SETTING);
        }
    }

    private static View find(View view, int x, int y) {
        if (view.getVisibility() != View.VISIBLE) return null;
        if (view instanceof ActionBarMenuSubItem || view instanceof MessageMenuCompactView.Button) {
            final Rect visible = new Rect();
            if (!view.isEnabled() || !view.getLocalVisibleRect(visible)) return null;
            final int[] location = new int[2];
            view.getLocationOnScreen(location);
            visible.offset(location[0], location[1]);
            return visible.contains(x, y) ? view : null;
        }
        if (view instanceof ViewGroup) {
            final ViewGroup group = (ViewGroup) view;
            for (int i = group.getChildCount() - 1; i >= 0; i--) {
                final View found = find(group.getChildAt(i), x, y);
                if (found != null) return found;
            }
        }
        return null;
    }
}
