#!/usr/bin/env python3
"""SafeGram fixes applied after rebranding: no donations/promo, history bugs, links.

Every edit requires the exact expected number of matches and fails otherwise.
"""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: safegram_fixes.py <upstream-checkout>")
JAVA = Path(sys.argv[1]).resolve() / "TMessagesProj/src/main/java"
CLIENT = "com/safegram/client/"


def sub(rel: str, pattern: str, new: str, count: int = 1) -> None:
    path = JAVA / rel
    text, found = re.subn(pattern, lambda _: new, path.read_text(encoding="utf-8"), flags=re.S)
    if found != count:
        raise SystemExit(f"{rel}: expected {count} match(es), found {found}: {pattern[:90]!r}")
    path.write_text(text, encoding="utf-8")


def literal(rel: str, old: str, new: str, count: int = 1) -> None:
    sub(rel, re.escape(old), new, count)


# --- Donations and third-party promo ---
config = CLIENT + "donates/SafeGramDonatesConfig.kt"
sub(config, r"private val REMOTE_URLS = listOf\(.*?\n    \)",
    "private val REMOTE_URLS = emptyList<String>()")
sub(config, r"private val defaults = mapOf\(.*?\n    \)",
    "private val defaults = emptyMap<String, Entry>()")

navigator = CLIENT + "preferences/SafeGramPreferencesNavigator.kt"
literal(navigator, "DonatesPreferencesEntry().forceShowDonates(force).also(fragment::presentFragment)",
        "fragment // SafeGram takes no donations")
literal(navigator, "AlternativeSupportScreen().also(fragment::presentFragment)",
        "fragment // no third-party promo")

# Settings: drop the whole "Support" section (donations and promo services).
settings = CLIENT + "preferences/CGPreferencesEntry.java"
sub(settings,
    r"        items\.add\(UItem\.asHeader\(getString\(R\.string\.DP_Support\)\)\);.*?"
    r"(?=        if \(SafeGramFirebaseConfig\.INSTANCE\.getShowProxyInSettings\(\))",
    "")

about = CLIENT + "preferences/AboutPreferencesEntry.java"
sub(about, r"if \(getConnectionsManager\(\)\.isTestBackend\(\)\) \{\s*donateView\.setVisibility\(View\.GONE\);\s*\}",
    "donateView.setVisibility(View.GONE);")

# --- Links ---
literal(about, "https://gitlab.com/safegram1/SafeGram-project",
        "https://github.com/safegram-official/SafeGram", 2)
literal(CLIENT + "preferences/DonatesPreferencesEntry.java",
        "https://t.me/SafeGramSupport", "https://t.me/scam_beta")

# --- Deleted-message history ---
storage = "org/telegram/messenger/MessagesStorage.java"
# Without a dialog id, message ids are only unique outside channels.
literal(storage, '(dialogId == 0 ? "1" : "uid = " + dialogId)',
        '(dialogId == 0 ? "is_channel = 0" : "uid = " + dialogId)')
literal(storage, 'database.executeFast("DELETE FROM edited_message_history").stepThis().dispose();',
        'database.executeFast("DELETE FROM edited_message_history").stepThis().dispose();\n'
        '                database.executeFast("DELETE FROM safegram_deleted_messages").stepThis().dispose();')
# The user's own deletions must not be kept.
sub("org/telegram/messenger/MessagesController.java",
    r"[ \t]*if \(!scheduled && !quickReplies && !welcomeMessages\) \{\s*"
    r"getMessagesStorage\(\)\.preserveDeletedMessagesForSafeGram\(dialogId, messages\);\s*\}\n",
    "")

print("SafeGram fixes applied: donations and promo removed, history and links fixed.")


# --- Main tab editor: functional preview, drag reordering, and persistence ---
# This is an independent SafeGram implementation using the public Android view
# APIs and the existing Telegram tab factory. It does not copy the fork-only
# implementation that was intentionally blanked in the pinned source.
appearance_config_rel = CLIENT + "core/configs/CherrygramAppearanceConfig.kt"
literal(
    appearance_config_rel,
    '    var mainTabsOrder by sharedPreferences.string("AP_MainTabsPosition_New", "SETTINGS,CHATS,!PROFILE,!CONTACTS,!CALLS,SEARCH")',
    '    var mainTabsOrder by sharedPreferences.string("AP_MainTabsPosition_New", "CHATS,CONTACTS,SETTINGS,CALLS,PROFILE,SEARCH")'
)

main_tabs_manager_rel = CLIENT + "core/ui/mainTabs/MainTabsManager.kt"
literal(
    main_tabs_manager_rel,
    '    private const val DEFAULT_ORDER = "SETTINGS,CHATS,PROFILE,!CONTACTS,!CALLS,SEARCH"',
    '    private const val DEFAULT_ORDER = "CHATS,CONTACTS,SETTINGS,CALLS,PROFILE,SEARCH"\n'
    '    private const val LEGACY_DEFAULT_ORDER = "SETTINGS,CHATS,!PROFILE,!CONTACTS,!CALLS,SEARCH"\n'
    '    private const val LEGACY_DEFAULT_ORDER_WITH_PROFILE = "SETTINGS,CHATS,PROFILE,!CONTACTS,!CALLS,SEARCH"'
)
literal(
    main_tabs_manager_rel,
    '        val value = CherrygramAppearanceConfig.mainTabsOrder ?: DEFAULT_ORDER',
    '        val configuredOrder = CherrygramAppearanceConfig.mainTabsOrder\n'
    '        val value = if (configuredOrder == null || configuredOrder == LEGACY_DEFAULT_ORDER ||\n'
    '            configuredOrder == LEGACY_DEFAULT_ORDER_WITH_PROFILE) {\n'
    '            CherrygramAppearanceConfig.mainTabsOrder = DEFAULT_ORDER\n'
    '            DEFAULT_ORDER\n'
    '        } else configuredOrder'
)
literal(
    main_tabs_manager_rel,
    '                val enabled = newType == TabType.NEWS && UserConfig.getInstance(UserConfig.selectedAccount).isPremium\n'
    '                result.add(if (searchIndex == -1) result.size else searchIndex, Tab(newType, enabled))',
    '                result.add(if (searchIndex == -1) result.size else searchIndex, Tab(newType, false))'
)

tabs_preferences_rel = CLIENT + "preferences/tabs/MainTabsPreferencesEntry.java"
literal(
    tabs_preferences_rel,
    '        CherrygramAppearanceConfig.INSTANCE.setMainTabsOrder("SETTINGS,CHATS,!PROFILE,!CONTACTS,!CALLS,SEARCH");',
    '        CherrygramAppearanceConfig.INSTANCE.setMainTabsOrder("CHATS,CONTACTS,SETTINGS,CALLS,PROFILE,SEARCH");'
)
literal(
    tabs_preferences_rel,
    '    private void onTabsChanged() {\n'
    '        tabsChanged = true;\n'
    '        if (getParentLayout() != null) {\n'
    '            getParentLayout().rebuildAllFragmentViews(false, false);\n'
    '        }\n'
    '    }',
    '    private void onTabsChanged() {\n'
    '        tabsChanged = true;\n'
    '        MainTabsManager.INSTANCE.saveTabs(tabs);\n'
    '        if (getParentLayout() != null) {\n'
    '            getParentLayout().rebuildAllFragmentViews(false, false);\n'
    '        }\n'
    '    }'
)

main_tabs_preview_source = r'''/**
 * SafeGram bottom-tab editor preview.
 *
 * The editor uses the same tab factory as the real chat-list tab bar. A short
 * tap toggles visibility; a long horizontal drag changes order. Changes are
 * persisted by MainTabsPreferencesEntry through MainTabsManager.saveTabs().
 */
package com.safegram.client.preferences.tabs;

import android.content.Context;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;

import java.util.Collections;
import java.util.List;

import me.vkryl.android.animator.FactorAnimator;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.glass.GlassTabView;

import com.safegram.client.core.ui.mainTabs.MainTabsManager;

public class MainTabsPreviewCell extends ViewGroup implements FactorAnimator.Target {

    private List<MainTabsManager.Tab> tabs = Collections.emptyList();
    private Theme.ResourcesProvider resourcesProvider;
    private int currentAccount;
    private boolean fromSettings;
    private boolean showSearch;
    private boolean editMode;
    private Runnable onTabsChanged;

    private final int touchSlop;
    private View dragCandidate;
    private float downRawX;
    private long downAt;
    private boolean dragging;

    public MainTabsPreviewCell(Context context) {
        super(context);
        touchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        setClipToPadding(false);
        setClipChildren(false);
    }

    @Override
    public void onFactorChanged(int id, float factor, float fraction, FactorAnimator callee) {
        // No animated factor is owned by this editor.
    }

    public void setEditMode(boolean editMode) {
        this.editMode = editMode;
        refreshTabStates();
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
        this.tabs = tabs == null ? Collections.emptyList() : tabs;
        this.resourcesProvider = resourcesProvider;
        this.currentAccount = currentAccount;
        this.fromSettings = fromSettings;
        this.showSearch = showSearch;
        removeAllViews();

        for (MainTabsManager.Tab tab : this.tabs) {
            final GlassTabView tabView = MainTabsManager.INSTANCE.createTabView(
                    context,
                    resourcesProvider,
                    currentAccount,
                    tab.getType(),
                    fromSettings,
                    showSearch
            );
            tabView.setFocusable(true);
            tabView.setClickable(true);
            tabView.setContentDescription(
                    getResources().getString(tab.getType() == MainTabsManager.TabType.CHATS
                            ? org.telegram.messenger.R.string.MainTabsChats
                            : tab.getType() == MainTabsManager.TabType.CONTACTS
                            ? org.telegram.messenger.R.string.MainTabsContacts
                            : tab.getType() == MainTabsManager.TabType.CALLS
                            ? org.telegram.messenger.R.string.Calls
                            : tab.getType() == MainTabsManager.TabType.PROFILE
                            ? org.telegram.messenger.R.string.MainTabsProfile
                            : tab.getType() == MainTabsManager.TabType.NEWS
                            ? org.telegram.messenger.R.string.NewsTitle
                            : tab.getType() == MainTabsManager.TabType.SEARCH
                            ? org.telegram.messenger.R.string.Search
                            : org.telegram.messenger.R.string.Settings)
            );
            tabView.setOnClickListener(v -> toggleTab(v));
            tabView.setOnTouchListener(this::handleTabTouch);
            addView(tabView, new ViewGroup.LayoutParams(
                    LayoutParams.WRAP_CONTENT,
                    LayoutParams.MATCH_PARENT
            ));
        }
        refreshTabStates();
        requestLayout();
    }

    private void toggleTab(View view) {
        if (!editMode) return;
        int index = indexOfChild(view);
        if (index < 0 || index >= tabs.size()) return;

        MainTabsManager.Tab tab = tabs.get(index);
        if (tab.getType() == MainTabsManager.TabType.CHATS && tab.enabled) return;

        int enabledCount = 0;
        for (MainTabsManager.Tab candidate : tabs) {
            if (candidate.enabled) enabledCount++;
        }
        if (tab.enabled && enabledCount <= 1) return;

        tab.enabled = !tab.enabled;
        refreshTabStates();
        notifyTabsChanged();
    }

    private boolean handleTabTouch(View view, MotionEvent event) {
        if (!editMode) return false;

        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                dragCandidate = view;
                downRawX = event.getRawX();
                downAt = SystemClock.uptimeMillis();
                dragging = false;
                return false;

            case MotionEvent.ACTION_MOVE:
                if (dragCandidate != view) return false;
                float deltaX = event.getRawX() - downRawX;
                if (!dragging
                        && SystemClock.uptimeMillis() - downAt >= ViewConfiguration.getLongPressTimeout()
                        && Math.abs(deltaX) > touchSlop) {
                    dragging = true;
                    view.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
                    ViewParentCompat.disallowParentIntercept(this, true);
                    view.setAlpha(0.65f);
                }
                if (dragging) {
                    int target = findTargetIndex(event.getRawX());
                    int from = indexOfChild(view);
                    if (target >= 0 && from >= 0 && target != from) {
                        moveTab(from, target, view);
                    }
                    return true;
                }
                return false;

            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                if (dragCandidate == view && dragging) {
                    dragging = false;
                    dragCandidate = null;
                    ViewParentCompat.disallowParentIntercept(this, false);
                    refreshTabStates();
                    notifyTabsChanged();
                    return true;
                }
                dragCandidate = null;
                dragging = false;
                return false;
            default:
                return dragging;
        }
    }

    private int findTargetIndex(float rawX) {
        int[] location = new int[2];
        getLocationOnScreen(location);
        float x = rawX - location[0];
        int nearest = -1;
        float nearestDistance = Float.MAX_VALUE;
        for (int i = 0; i < getChildCount(); i++) {
            View child = getChildAt(i);
            float center = child.getLeft() + child.getWidth() / 2f;
            float distance = Math.abs(center - x);
            if (distance < nearestDistance) {
                nearestDistance = distance;
                nearest = i;
            }
        }
        return nearest;
    }

    private void moveTab(int from, int to, View movingView) {
        if (from < 0 || to < 0 || from >= tabs.size() || to >= tabs.size()) return;
        Collections.swap(tabs, from, to);
        removeViewAt(from);
        addView(movingView, to, new ViewGroup.LayoutParams(
                LayoutParams.WRAP_CONTENT,
                LayoutParams.MATCH_PARENT
        ));
        refreshTabStates();
        requestLayout();
    }

    private void refreshTabStates() {
        int count = Math.min(getChildCount(), tabs.size());
        for (int i = 0; i < count; i++) {
            View child = getChildAt(i);
            MainTabsManager.Tab tab = tabs.get(i);
            child.setAlpha(tab.enabled ? 1f : 0.38f);
            // The preview has no active destination; enabled/disabled state is shown by alpha.
            child.setEnabled(editMode);
        }
    }

    private void notifyTabsChanged() {
        if (onTabsChanged != null) onTabsChanged.run();
    }

    @Override
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int width = resolveSize(MeasureSpec.getSize(widthMeasureSpec), widthMeasureSpec);
        int height = resolveSize(MeasureSpec.getSize(heightMeasureSpec), heightMeasureSpec);
        int count = getChildCount();
        int baseWidth = count == 0 ? 0 : width / count;
        int remainder = count == 0 ? 0 : width - baseWidth * count;

        for (int i = 0; i < count; i++) {
            int childWidth = baseWidth + (i == count - 1 ? remainder : 0);
            getChildAt(i).measure(
                    MeasureSpec.makeMeasureSpec(childWidth, MeasureSpec.EXACTLY),
                    MeasureSpec.makeMeasureSpec(height, MeasureSpec.EXACTLY)
            );
        }
        setMeasuredDimension(width, height);
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        int count = getChildCount();
        if (count == 0) return;

        int width = right - left;
        int baseWidth = width / count;
        int x = 0;
        for (int i = 0; i < count; i++) {
            int childWidth = baseWidth + (i == count - 1 ? width - baseWidth * count : 0);
            View child = getChildAt(i);
            child.layout(x, 0, x + childWidth, bottom - top);
            x += childWidth;
        }
    }

    /** Keeps the gesture local to the preview so the settings list does not scroll during a drag. */
    private static final class ViewParentCompat {
        static void disallowParentIntercept(View view, boolean disallow) {
            if (view.getParent() != null) {
                view.getParent().requestDisallowInterceptTouchEvent(disallow);
            }
        }
    }
}
'''

preview_path = JAVA / (CLIENT + "preferences/tabs/MainTabsPreviewCell.java")
preview_path.parent.mkdir(parents=True, exist_ok=True)
preview_path.write_text(main_tabs_preview_source, encoding="utf-8")

preview_check = preview_path.read_text(encoding="utf-8")
for required in (
    "onMeasure(int widthMeasureSpec, int heightMeasureSpec)",
    "onLayout(boolean changed",
    "setOnTabsChangedListener",
    "Collections.swap(tabs, from, to)",
    "MainTabsManager.INSTANCE.createTabView",
    "notifyTabsChanged()"
):
    if required not in preview_check:
        raise SystemExit("Main-tabs editor is incomplete: " + required)

print("SafeGram main-tab editor implemented: visibility toggles, drag reorder, five default destinations and persisted order.")


# --- SafeGram local client features do not inherit Cherrygram donation locks ---
messages_preferences_rel = CLIENT + "preferences/MessagesPreferencesEntry.java"
literal(
    messages_preferences_rel,
    "applyProSpan(getString(R.string.CP_Message_Filtering), getResourceProvider())",
    "getString(R.string.CP_Message_Filtering)"
)

constMessageFilters = CLIENT + "preferences/MessageFiltersPreferencesEntry.java"
literal(
    constMessageFilters,
    "boolean requireDonate = !PremiumLicense.isFeatureUnlocked(PremiumLicense.FEATURE_MESSAGE_FILTERS);",
    "boolean requireDonate = false;",
    2
)
literal(
    constMessageFilters,
    "SettingsHelper.applyProSpan(getString(R.string.CP_Message_Filtering_Filter), getResourceProvider())",
    "getString(R.string.CP_Message_Filtering_Filter)"
)

constMessageMenu = CLIENT + "preferences/MessageMenuPreferencesEntry.java"
literal(
    constMessageMenu,
    "boolean requireDonate = !PremiumLicense.isFeatureUnlocked(PremiumLicense.FEATURE_IOS_MESSAGE_MENU);",
    "boolean requireDonate = false;"
)
literal(
    constMessageMenu,
    "boolean requireDonate2 = !DonatesManager.INSTANCE.checkAllDonatedAccounts() && !DonatesManager.INSTANCE.checkAllDonatedAccountsForMarketplace();",
    "boolean requireDonate2 = false;"
)
literal(
    constMessageMenu,
    "requireDonate = !DonatesManager.INSTANCE.checkAllDonatedAccounts() && !DonatesManager.INSTANCE.checkAllDonatedAccountsForMarketplace();",
    "requireDonate = false;"
)
literal(
    constMessageMenu,
    "requireDonate = !PremiumLicense.isFeatureUnlocked(PremiumLicense.FEATURE_IOS_MESSAGE_MENU);",
    "requireDonate = false;"
)
literal(
    constMessageMenu,
    "applyProSpan(getString(R.string.CP_BlurMessageMenu), getResourceProvider())",
    "getString(R.string.CP_BlurMessageMenu)"
)
literal(
    constMessageMenu,
    "applyProSpan(getString(R.string.CP_MessageMenuCompactLayout), getResourceProvider())",
    "getString(R.string.CP_MessageMenuCompactLayout)"
)


# --- Make the message-menu background switch control the real native popup ---
chat_activity_rel = "org/telegram/ui/ChatActivity.java"
literal(
    chat_activity_rel,
    '''            if (!getMessageMenuHelper().allowNewMessageMenu()) {
                ThemeBind.backgroundColor(popupLayout, Theme.key_actionBarDefaultSubmenuBackground, getResourceProvider());

                updateScrimSourceBitmap();

                popupLayout.setBackground(scrimBlur3Factory.create(popupLayout, true)
                        .setColorProvider(BlurredBackgroundProviderImpl.messageMenuBackground(resourceProvider))
                        .setRadius(dp(12))
                        .setPadding(dp(8)));
            }''',
    '''            if (!getMessageMenuHelper().allowNewMessageMenu()
                    && CherrygramMessagesConfig.INSTANCE.getBlurMessageMenuBackground()) {
                ThemeBind.backgroundColor(popupLayout, Theme.key_actionBarDefaultSubmenuBackground, getResourceProvider());

                updateScrimSourceBitmap();

                popupLayout.setBackground(scrimBlur3Factory.create(popupLayout, true)
                        .setColorProvider(BlurredBackgroundProviderImpl.messageMenuBackground(resourceProvider))
                        .setRadius(dp(12))
                        .setPadding(dp(8)));
            }'''
)
