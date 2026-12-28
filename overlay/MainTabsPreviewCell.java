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

/**
 * SafeGram modification: tab preview editor.
 * Tap a tab to show or hide it; hold and drag it to change its order.
 * The search button always stays last, as it does in the real bottom bar.
 */
package com.safegram.client.preferences.tabs;

import android.content.Context;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.glass.GlassTabView;

import java.util.List;

import me.vkryl.android.animator.FactorAnimator;
import com.safegram.client.core.ui.mainTabs.MainTabsManager;

public class MainTabsPreviewCell extends ViewGroup implements FactorAnimator.Target {

    private static final float HIDDEN_ALPHA = 0.30f;
    private static final float LIFT_SCALE = 1.15f;

    private List<MainTabsManager.Tab> tabs;
    private boolean editMode;
    private Runnable onTabsChanged;

    private final int touchSlop;
    private float downX;
    private float downY;
    private float lastX;
    private int downIndex = -1;
    private int dragIndex = -1;
    private View dragView;
    private boolean moved;
    private boolean orderChanged;

    private final Runnable startDrag = this::startDrag;

    public MainTabsPreviewCell(Context context) {
        super(context);
        touchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        setClipChildren(false);
        setClipToPadding(false);
    }

    @Override
    public void onFactorChanged(int id, float factor, float fraction, FactorAnimator callee) {
        invalidate();
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int width = MeasureSpec.getSize(widthMeasureSpec);
        int height = MeasureSpec.getMode(heightMeasureSpec) == MeasureSpec.EXACTLY
                ? MeasureSpec.getSize(heightMeasureSpec)
                : AndroidUtilities.dp(48);
        int count = getChildCount();
        int itemWidth = count == 0 ? 0 : width / count;
        for (int i = 0; i < count; i++) {
            getChildAt(i).measure(MeasureSpec.makeMeasureSpec(itemWidth, MeasureSpec.EXACTLY),
                    MeasureSpec.makeMeasureSpec(height, MeasureSpec.EXACTLY));
        }
        setMeasuredDimension(width, height);
    }

    @Override
    protected void onLayout(boolean changed, int l, int t, int r, int b) {
        layoutTabs(r - l, b - t);
    }

    private void layoutTabs(int width, int height) {
        int count = getChildCount();
        if (count == 0) return;
        int itemWidth = width / count;
        for (int i = 0; i < count; i++) {
            getChildAt(i).layout(i * itemWidth, 0, (i + 1) * itemWidth, height);
        }
    }

    public void setEditMode(boolean editMode) {
        this.editMode = editMode;
    }

    public void setOnTabsChangedListener(Runnable onTabsChanged) {
        this.onTabsChanged = onTabsChanged;
    }

    public void setTabs(
            List<MainTabsManager.Tab> tabs,
            Context context,
            Theme.ResourcesProvider resourcesProvider,
            int currentAccount,
            boolean fromSettings,
            boolean showSearch
    ) {
        this.tabs = tabs;
        cancelGesture();
        removeAllViews();
        if (tabs == null) return;
        moveSearchToEnd(tabs);
        for (MainTabsManager.Tab tab : tabs) {
            GlassTabView tabView = MainTabsManager.INSTANCE.createTabView(
                    context, resourcesProvider, currentAccount, tab.getType(), fromSettings, showSearch
            );
            tabView.setAlpha(tab.enabled ? 1.0f : HIDDEN_ALPHA);
            describe(tabView, tab);
            // Touches are handled by this group; the listener serves accessibility services.
            tabView.setOnClickListener(v -> toggle(indexOfChild(v)));
            addView(tabView, new LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.MATCH_PARENT));
        }
    }

    private static void moveSearchToEnd(List<MainTabsManager.Tab> tabs) {
        for (int i = 0; i < tabs.size() - 1; i++) {
            if (tabs.get(i).getType() == MainTabsManager.TabType.SEARCH) {
                tabs.add(tabs.remove(i));
                return;
            }
        }
    }

    private static void describe(View view, MainTabsManager.Tab tab) {
        view.setContentDescription(tab.getType().name() + (tab.enabled ? ", visible" : ", hidden"));
    }

    private void toggle(int index) {
        if (!editMode || tabs == null || index < 0 || index >= tabs.size()) return;
        MainTabsManager.Tab tab = tabs.get(index);
        if (tab.getType() == MainTabsManager.TabType.CHATS) return;
        tab.enabled = !tab.enabled;
        View view = getChildAt(index);
        view.animate().alpha(tab.enabled ? 1.0f : HIDDEN_ALPHA).setDuration(200).start();
        describe(view, tab);
        view.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
        notifyTabsChanged();
    }

    private void notifyTabsChanged() {
        if (onTabsChanged != null) onTabsChanged.run();
    }

    private int findTabIndex(float x) {
        if (tabs == null || tabs.isEmpty() || getWidth() <= 0) return -1;
        int index = (int) (x / (getWidth() / (float) tabs.size()));
        return Math.max(0, Math.min(tabs.size() - 1, index));
    }

    private boolean isSearch(int index) {
        return tabs.get(index).getType() == MainTabsManager.TabType.SEARCH;
    }

    @Override
    public boolean onInterceptTouchEvent(MotionEvent event) {
        return editMode;
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {
        if (!editMode || tabs == null || tabs.isEmpty()) return false;
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                cancelGesture();
                downX = lastX = event.getX();
                downY = event.getY();
                downIndex = findTabIndex(downX);
                moved = false;
                if (downIndex >= 0 && !isSearch(downIndex)) {
                    postDelayed(startDrag, ViewConfiguration.getLongPressTimeout());
                }
                return true;
            case MotionEvent.ACTION_MOVE:
                lastX = event.getX();
                if (dragView != null) {
                    drag();
                } else if (Math.abs(event.getX() - downX) > touchSlop || Math.abs(event.getY() - downY) > touchSlop) {
                    moved = true;
                    removeCallbacks(startDrag);
                }
                return true;
            case MotionEvent.ACTION_UP:
                removeCallbacks(startDrag);
                if (dragView != null) {
                    finishDrag();
                } else if (!moved) {
                    toggle(downIndex);
                }
                downIndex = -1;
                return true;
            case MotionEvent.ACTION_CANCEL:
                removeCallbacks(startDrag);
                if (dragView != null) finishDrag();
                downIndex = -1;
                return true;
        }
        return true;
    }

    private void startDrag() {
        if (downIndex < 0 || downIndex >= getChildCount()) return;
        dragIndex = downIndex;
        dragView = getChildAt(dragIndex);
        orderChanged = false;
        if (getParent() != null) getParent().requestDisallowInterceptTouchEvent(true);
        performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
        dragView.animate().cancel();
        dragView.setTranslationZ(AndroidUtilities.dp(4));
        dragView.animate().scaleX(LIFT_SCALE).scaleY(LIFT_SCALE).setDuration(150).start();
        drag();
    }

    private void drag() {
        int count = tabs.size();
        float itemWidth = getWidth() / (float) count;
        int lastDraggable = isSearch(count - 1) ? count - 2 : count - 1;
        int target = Math.max(0, Math.min(lastDraggable, findTabIndex(lastX)));
        if (target != dragIndex) {
            move(dragIndex, target);
            dragIndex = target;
        }
        float center = Math.max(itemWidth / 2f, Math.min((lastDraggable + 0.5f) * itemWidth, lastX));
        dragView.setTranslationX(center - (dragIndex + 0.5f) * itemWidth);
    }

    private void move(int from, int to) {
        float[] oldPositions = new float[getChildCount()];
        for (int i = 0; i < getChildCount(); i++) oldPositions[i] = getChildAt(i).getX();

        tabs.add(to, tabs.remove(from));
        View view = getChildAt(from);
        detachViewFromParent(view);
        attachViewToParent(view, to, view.getLayoutParams());
        layoutTabs(getWidth(), getHeight());
        orderChanged = true;

        // The other tabs slide into their new places.
        for (int i = 0; i < getChildCount(); i++) {
            View child = getChildAt(i);
            if (child == dragView) continue;
            int oldIndex = i;
            if (from < to && i >= from && i < to) oldIndex = i + 1;
            if (from > to && i > to && i <= from) oldIndex = i - 1;
            if (oldIndex == i) continue;
            child.setTranslationX(oldPositions[oldIndex] - child.getLeft());
            child.animate().translationX(0).setDuration(220)
                    .setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT).start();
        }
        invalidate();
    }

    private void finishDrag() {
        View view = dragView;
        dragView = null;
        dragIndex = -1;
        view.animate().translationX(0).scaleX(1f).scaleY(1f).setDuration(220)
                .setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT)
                .withEndAction(() -> view.setTranslationZ(0)).start();
        if (orderChanged) {
            orderChanged = false;
            notifyTabsChanged();
        }
    }

    private void cancelGesture() {
        removeCallbacks(startDrag);
        dragView = null;
        dragIndex = -1;
        downIndex = -1;
    }

    @Override
    protected void onDetachedFromWindow() {
        cancelGesture();
        super.onDetachedFromWindow();
    }
}
