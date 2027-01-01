#!/usr/bin/env python3
"""Замки разделов и биометрия, коды-пароли, автоответчик, Whisper, сохранение историй."""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent.parent / "overlay"
java = root / "TMessagesProj/src/main/java"
messenger = java / "org/telegram/messenger"
ui = java / "org/telegram/ui"
client = java / "com/safegram/client"
preferences = client / "preferences"


def replace(path, old, new, count=1):
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"circled: {path.name}: ожидалось {count} совпадений, найдено {found}: {old[:90]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def between(path, start, end, new):
    """Заменяет участок от начала `start` до начала `end` (сам `end` остаётся)."""
    text = path.read_text(encoding="utf-8")
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise SystemExit(f"circled: {path.name}: не найден участок {start[:60]!r}")
    path.write_text(text[:text.index(start)] + new + text[text.index(end):], encoding="utf-8")


for name in ("SafeGramRules", "SafeGramLock", "SafeGramCodes", "SafeGramAutoReply",
             "SafeGramAutoReplyService", "SafeGramWhisper"):
    shutil.copyfile(overlay / f"{name}.java", messenger / f"{name}.java")
for name in ("SafeGramAutoReplyPreferencesEntry", "SafeGramCodesPreferencesEntry"):
    shutil.copyfile(overlay / f"{name}.java", preferences / f"{name}.java")

# ---------------------------------------------------------------- замки разделов
LOCK = "org.telegram.messenger.SafeGramLock"
for path, call, count in (
        (ui / "ActionBar/INavigationLayout.java", "CGBiometricPrompt.prompt(getParentActivity(),", 4),
        (ui / "ContactsActivity.java", "CGBiometricPrompt.prompt(getParentActivity(),", 2),
        (ui / "LaunchActivity.java", "CGBiometricPrompt.prompt(bf.getParentActivity(),", 3)):
    replace(path, call, call.replace("CGBiometricPrompt", LOCK), count)
# Только открытие чатов; подтверждение удаления спрашивает отпечаток всегда.
replace(ui / "ProfileActivity.java",
        "CGBiometricPrompt.prompt(getParentActivity(), () -> {\n                    chatActivity.setPreloadedSticker",
        LOCK + ".prompt(getParentActivity(), () -> {\n                    chatActivity.setPreloadedSticker")
replace(ui / "ChatActivity.java",
        "CGBiometricPrompt.prompt(getParentActivity(), () -> {\n                            getChatActivityHelper().forwardWithPasscode(",
        LOCK + ".prompt(getParentActivity(), () -> {\n                            getChatActivityHelper().forwardWithPasscode(")
dialogs = ui / "DialogsActivity.java"
text = dialogs.read_text(encoding="utf-8")
at = text.index("() -> openChatPreviewCG(args")
call = text.rindex("CGBiometricPrompt.prompt(", 0, at)
dialogs.write_text(text[:call] + LOCK + text[call + len("CGBiometricPrompt"):], encoding="utf-8")

replace(ui / "ActionBar/ActionBarLayout.java",
        "        ActionBarPopupWindow.ActionBarPopupWindowLayout menu = params.menuView;\n\n"
        "        if (fragment == null || checkTransitionAnimation()",
        "        ActionBarPopupWindow.ActionBarPopupWindowLayout menu = params.menuView;\n\n"
        "        if (fragment != null && getParentActivity() != null && " + LOCK + ".blocks(fragment)) {\n"
        "            " + LOCK + ".prompt(getParentActivity(), () -> presentFragment(params));\n"
        "            return false;\n"
        "        }\n\n"
        "        if (fragment == null || checkTransitionAnimation()")

tabs = ui / "MainTabsActivity.java"
replace(tabs,
        "                selectTab(index, true);\n                if (viewPager != null) {\n"
        "                    viewPager.scrollToPosition(index);\n                }\n",
        "                Runnable safeGramOpen = () -> {\n"
        "                    selectTab(index, true);\n"
        "                    if (viewPager != null) {\n"
        "                        viewPager.scrollToPosition(index);\n"
        "                    }\n"
        "                };\n"
        "                if (safeGramTabLocked(type)) {\n"
        "                    " + LOCK + ".prompt(getParentActivity(), safeGramOpen);\n"
        "                } else {\n"
        "                    safeGramOpen.run();\n"
        "                }\n")
replace(tabs,
        "    private boolean canScrollInternal(MotionEvent ev, boolean forward) {\n"
        "        final BaseFragment fragment = getCurrentVisibleFragment();\n",
        "    private static boolean safeGramTabLocked(MainTabsManager.TabType type) {\n"
        "        return type == MainTabsManager.TabType.SETTINGS && " + LOCK + ".settingsLocked()\n"
        "                || type == MainTabsManager.TabType.CALLS && " + LOCK + ".callsLocked();\n"
        "    }\n\n"
        "    private boolean canScrollInternal(MotionEvent ev, boolean forward) {\n"
        "        final BaseFragment fragment = getCurrentVisibleFragment();\n"
        "        // Смахиванием в закрытый раздел попасть нельзя — только нажатием и отпечатком.\n"
        "        final int safeGramNext = viewPager.getCurrentPosition() + (forward ? 1 : -1);\n"
        "        if (safeGramNext >= 0 && safeGramNext < getTabTypes().size() && safeGramTabLocked(getTabTypes().get(safeGramNext))) {\n"
        "            return false;\n"
        "        }\n")

# ---------------------------------------------------------------- экран «Конфиденциальность»
privacy = preferences / "PrivacyPreferencesEntry.java"
between(privacy,
        "        if (getChatsPasswordHelper().checkBiometricAvailable()) {\n            items.add(UItem.asShadow(null));\n",
        "        items.add(UItem.asButton(testFingerprintRow,",
        """        items.add(UItem.asShadow(null));
        items.add(UItem.asButton(safeGramCodesRow, R.drawable.msg_pin_code, "Коды-пароли и тревожный код"));
        items.add(UItem.asShadow("Свой код для каждого аккаунта и код для выхода из всех аккаунтов."));

        if (getChatsPasswordHelper().checkBiometricAvailable()) {
            items.add(UItem.asHeader("Заблокированные действия"));
            items.add(SettingsHelper.asSwitchCG(askBiometricsToOpenArchivedChatsRow, "Архивированные чаты")
                    .setChecked(SafeGramPrivacyConfig.INSTANCE.getAskBiometricsToOpenArchive()));
            items.add(SettingsHelper.asSwitchCG(safeGramLockCallsRow, "История вызовов")
                    .setChecked(org.telegram.messenger.SafeGramLock.isOn(org.telegram.messenger.SafeGramLock.CALLS)));
            items.add(SettingsHelper.asSwitchCG(askBiometricsToOpenSecretChatsRow, "Секретные чаты")
                    .setChecked(SafeGramPrivacyConfig.INSTANCE.getAskBiometricsToOpenEncrypted()));
            items.add(SettingsHelper.asSwitchCG(safeGramLockSettingsRow, "Настройки")
                    .setChecked(org.telegram.messenger.SafeGramLock.isOn(org.telegram.messenger.SafeGramLock.SETTINGS))
                    .slug("passcodeLock"));
            items.add(SettingsHelper.asSwitchCG(askBiometricsToOpenChatsRow, "Выбранные чаты")
                    .setChecked(SafeGramPrivacyConfig.INSTANCE.getAskBiometricsToOpenChat()));
            if (SafeGramPrivacyConfig.INSTANCE.getAskBiometricsToOpenChat()) {
                items.add(UItem.asButton(lockedChatsRow, R.drawable.msg_discussion, getString(R.string.SP_LockedChats), String.valueOf(getChatsPasswordHelper().getLockedChatsCount()))
                        .slug("lockedChats")
                );
            }
            items.add(UItem.asShadow("Открыть эти разделы можно только по отпечатку или лицу."));

            items.add(UItem.asHeader("Биометрия"));
            items.add(SettingsHelper.asSwitchCG(allowSystemPinRow, "Разрешить PIN-код")
                    .setChecked(SafeGramPrivacyConfig.INSTANCE.getAllowSystemPasscode())
                    .slug("useSystemPin"));
            items.add(UItem.asHeader("Запрашивать биометрию через…"));
            final int safeGramTimeout = org.telegram.messenger.SafeGramRules.lockTimeoutIndex(org.telegram.messenger.SafeGramLock.getTimeout());
            items.add(UItem.asSlideView(org.telegram.messenger.SafeGramRules.LOCK_TIMEOUT_NAMES, safeGramTimeout, index -> {
                org.telegram.messenger.SafeGramLock.setTimeout(org.telegram.messenger.SafeGramRules.LOCK_TIMEOUTS[index]);
                updateRows(true);
            }));
            items.add(UItem.asShadow(safeGramTimeout == 0
                    ? "Биометрия будет запрашиваться каждый раз."
                    : "Биометрия будет запрашиваться не чаще раза в " + org.telegram.messenger.SafeGramRules.LOCK_TIMEOUT_NAMES[safeGramTimeout] + "."));
            items.add(SettingsHelper.asSwitchCG(requireBiometricsToDeleteChatsRow, getString(R.string.SP_AskPinBeforeDelete), getString(R.string.SP_AskPinBeforeDelete_Desc))
                    .setChecked(SafeGramPrivacyConfig.INSTANCE.getAskPasscodeBeforeDelete())
                    .slug("askPasscodeToDelete")
            );
        } else {
            items.add(UItem.asShadow("Замки разделов появятся, когда в телефоне настроен отпечаток или разблокировка лицом."));
        }
""")
replace(privacy,
        "    private final int hideArchivedStoriesRow = 1390;\n",
        "    private final int hideArchivedStoriesRow = 1390;\n"
        "    private final int safeGramCodesRow = 201;\n"
        "    private final int safeGramLockCallsRow = 202;\n"
        "    private final int safeGramLockSettingsRow = 203;\n")
replace(privacy,
        "        if (item.id == hideArchivedStoriesRow) {\n",
        "        if (item.id == safeGramCodesRow) {\n"
        "            SafeGramCodesPreferencesEntry.open(this);\n"
        "        } else if (item.id == safeGramLockCallsRow || item.id == safeGramLockSettingsRow) {\n"
        "            String key = item.id == safeGramLockCallsRow ? org.telegram.messenger.SafeGramLock.CALLS\n"
        "                    : org.telegram.messenger.SafeGramLock.SETTINGS;\n"
        "            CGBiometricPrompt.prompt(getParentActivity(), () -> {\n"
        "                org.telegram.messenger.SafeGramLock.set(key, !org.telegram.messenger.SafeGramLock.isOn(key));\n"
        "                updateRows(true);\n"
        "            });\n"
        "        } else if (item.id == hideArchivedStoriesRow) {\n")

# ---------------------------------------------------------------- автоответчик
entry = preferences / "CGPreferencesEntry.java"
replace(entry, "    private final int spyRow = 12;\n",
        "    private final int spyRow = 12;\n    private final int autoReplyRow = 13;\n")
replace(entry,
        "                        \"Удалённые и изменённые сообщения\",\n                        true\n"
        "                )\n        );\n",
        "                        \"Удалённые и изменённые сообщения\",\n                        true\n"
        "                )\n        );\n"
        "        items.add(\n"
        "                SettingsActivity.SettingCell.Factory.of(\n"
        "                        autoReplyRow,\n"
        "                        IconBackgroundColors.ORANGE.top, IconBackgroundColors.ORANGE.bottom,\n"
        "                        R.drawable.msg_discussion,\n"
        "                        \"Автоответчик\",\n"
        "                        \"Ответ, когда вы не можете\",\n"
        "                        true\n"
        "                )\n"
        "        );\n")
replace(entry, "        if (item.id == spyRow) {\n",
        "        if (item.id == autoReplyRow) {\n"
        "            presentFragment(new SafeGramAutoReplyPreferencesEntry());\n"
        "        } else if (item.id == spyRow) {\n")

controller = messenger / "MessagesController.java"
replace(controller,
        "                    boolean isDialogCreated = createdDialogIds.contains(message.dialog_id);\n"
        "                    MessageObject obj = new MessageObject(currentAccount, message, usersDict, chatsDict, isDialogCreated, isDialogCreated);\n"
        "                    if (obj.type == MessageObject.TYPE_ACTION_PHOTO) {\n",
        "                    if (baseUpdate instanceof TL_update.TL_updateNewMessage) {\n"
        "                        SafeGramAutoReply.onMessage(currentAccount, message);\n"
        "                    }\n\n"
        "                    boolean isDialogCreated = createdDialogIds.contains(message.dialog_id);\n"
        "                    MessageObject obj = new MessageObject(currentAccount, message, usersDict, chatsDict, isDialogCreated, isDialogCreated);\n"
        "                    if (obj.type == MessageObject.TYPE_ACTION_PHOTO) {\n")
send = messenger / "SendMessagesHelper.java"
# Автоответ не считается ответом владельца: чат не отмечается прочитанным.
replace(send,
        "        if (scheduleDate == 0 && retryMessageObject == null && peer != 0) {\n"
        "            SafeGramGhost.afterSend(currentAccount, peer);\n",
        "        if (scheduleDate == 0 && retryMessageObject == null && peer != 0 && !SafeGramAutoReply.isSending()) {\n"
        "            SafeGramAutoReply.onOutgoing(currentAccount, peer);\n"
        "            SafeGramGhost.afterSend(currentAccount, peer);\n")

# Личные сообщения чаще приходят «коротким» обновлением, а после перерыва — догрузкой.
replace(controller,
        "                    getMessagesStorage().setLastPtsValue(updates.pts);\n"
        "                    boolean isDialogCreated = createdDialogIds.contains(message.dialog_id);\n",
        "                    getMessagesStorage().setLastPtsValue(updates.pts);\n"
        "                    if (updates instanceof TLRPC.TL_updateShortMessage) {\n"
        "                        SafeGramAutoReply.onMessage(currentAccount, message);\n"
        "                    }\n"
        "                    boolean isDialogCreated = createdDialogIds.contains(message.dialog_id);\n")
replace(controller,
        "                                    if (message.dialog_id == clientUserId) {\n"
        "                                        message.unread = false;\n"
        "                                        message.media_unread = false;\n"
        "                                        message.out = true;\n"
        "                                    }\n",
        "                                    if (message.dialog_id == clientUserId) {\n"
        "                                        message.unread = false;\n"
        "                                        message.media_unread = false;\n"
        "                                        message.out = true;\n"
        "                                    }\n"
        "                                    // Уже прочитанное на другом устройстве не требует автоответа.\n"
        "                                    if (message.out || message.unread) {\n"
        "                                        SafeGramAutoReply.onMessage(currentAccount, message);\n"
        "                                    }\n")

# ---------------------------------------------------------------- автоответчик в фоне
replace(messenger / "ApplicationLoader.java",
        "    private static volatile boolean applicationInited = false;\n",
        "    static volatile boolean applicationInited = false;\n")
replace(messenger / "ApplicationLoader.java",
        "        SharedPreferences preferences = MessagesController.getGlobalNotificationsSettings();\n"
        "        if (preferences == null) {\n"
        "            return;\n"
        "        }\n\n"
        "        boolean enabled;\n",
        "        SharedPreferences preferences = MessagesController.getGlobalNotificationsSettings();\n"
        "        if (preferences == null) {\n"
        "            return;\n"
        "        }\n"
        "        SafeGramAutoReplyService.sync();\n\n"
        "        boolean enabled;\n")
# При каждом открытии приложения: вернуть фоновую службу, если система её остановила.
launch = ui / "LaunchActivity.java"
replace(launch,
        "        ApplicationLoader.mainInterfacePausedStageQueue = false;\n",
        "        ApplicationLoader.mainInterfacePausedStageQueue = false;\n"
        "        org.telegram.messenger.SafeGramAutoReplyService.sync();\n")

manifest = root / "TMessagesProj/src/main/AndroidManifest.xml"
replace(manifest,
        '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />\n',
        '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />\n'
        '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />\n')
replace(manifest,
        "    </application>\n",
        '''        <service
            android:name=".SafeGramAutoReplyService"
            android:exported="false"
            android:foregroundServiceType="specialUse"
        >
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="User-enabled auto reply that keeps the messaging connection open" />
        </service>

    </application>
''')

# ---------------------------------------------------------------- расшифровка голосовых
replace(client / "core/configs/SafeGramMessagesConfig.kt",
        "    const val TRANSCRIPTION_PROVIDER_GEMINI = 1\n",
        "    const val TRANSCRIPTION_PROVIDER_GEMINI = 1\n"
        "    const val TRANSCRIPTION_PROVIDER_WHISPER = 2\n"
        "    const val TRANSCRIPTION_PROVIDER_AUTO = 3\n")

messages = preferences / "MessagesPreferencesEntry.java"
replace(messages,
        "    private final int geminiSettingsRow = 6, voiceTranscriptionRow = 7;\n",
        "    private final int geminiSettingsRow = 6, voiceTranscriptionRow = 7;\n"
        "    private final int cloudflareRow = 301;\n")
between(messages,
        "        items.add(UItem.asButton(voiceTranscriptionRow,",
        "        items.add(UItem.asHeader(getString(R.string.ActionsChartTitle)));",
        """        items.add(UItem.asShadow(null));

        items.add(UItem.asHeader("Расшифровка голосовых сообщений"));
        items.add(UItem.asButton(voiceTranscriptionRow, "Сервис распознавания", getTranscriptionProviderValue())
                .slug("vttProvider")
        );
        items.add(UItem.asButton(cloudflareRow, "Учётные данные Cloudflare"));
        items.add(UItem.asShadow("«Авто»: Whisper (Workers AI), когда нет Telegram Premium. "
                + "С Whisper запись отправляется в ваш аккаунт Cloudflare. Секретные чаты туда не уходят."));

""")
between(messages,
        "    private String getTranscriptionProviderValue() {",
        "    private String getLeftBottomButtonValue() {",
        """    private String getTranscriptionProviderValue() {
        return switch (SafeGramMessagesConfig.INSTANCE.getVoiceTranscriptionProvider()) {
            case SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_GEMINI -> getString(R.string.CP_GeminiAI_Header);
            case SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_WHISPER -> "Whisper (Workers AI)";
            case SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_AUTO -> "Авто";
            default -> "Telegram";
        };
    }

    private void showTranscriptionProviderSelector(Runnable runnable) {
        ArrayList<String> configStringKeys = new ArrayList<>();
        ArrayList<Integer> configValues = new ArrayList<>();

        configStringKeys.add("Авто");
        configValues.add(SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_AUTO);

        configStringKeys.add("Telegram");
        configValues.add(SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_TELEGRAM);

        configStringKeys.add("Whisper (Workers AI)");
        configValues.add(SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_WHISPER);

        configStringKeys.add(getString(R.string.CP_GeminiAI_Header));
        configValues.add(SafeGramMessagesConfig.TRANSCRIPTION_PROVIDER_GEMINI);

        PopupHelper.show(configStringKeys, "Сервис распознавания", configValues.indexOf(SafeGramMessagesConfig.INSTANCE.getVoiceTranscriptionProvider()), getContext(), i -> {
            SafeGramMessagesConfig.INSTANCE.setVoiceTranscriptionProvider(configValues.get(i));
            if (runnable != null) runnable.run();
        });
    }

""")
replace(messages,
        "        } else if (item.id == voiceTranscriptionRow) {\n",
        "        } else if (item.id == cloudflareRow) {\n"
        "            org.telegram.messenger.SafeGramWhisper.showCredentials(getContext());\n"
        "        } else if (item.id == voiceTranscriptionRow) {\n")

button = ui / "Components/TranscribeButton.java"
WHISPER = "org.telegram.messenger.SafeGramWhisper"
replace(button,
        "if ((premium || canTranscribeTrial(parent.getMessageObject()) || useLocal(parent.getMessageObject())) && parent",
        "if ((premium || canTranscribeTrial(parent.getMessageObject()) || useLocal(parent.getMessageObject())\n"
        "                    || " + WHISPER + ".use(parent.getMessageObject())) && parent")
replace(button,
        "if (canTranscribeTrial(parent.getMessageObject()) || useLocal(parent.getMessageObject()) || parent",
        "if (canTranscribeTrial(parent.getMessageObject()) || useLocal(parent.getMessageObject())\n"
        "                        || " + WHISPER + ".use(parent.getMessageObject()) || parent")
replace(button,
        "            } else if (useLocal(messageObject)) {\n                // [DICTATION] the model isn't here",
        "            } else if (" + WHISPER + ".use(messageObject)) {\n"
        "                safeGramWhisper(messageObject);\n"
        "            } else if (useLocal(messageObject)) {\n                // [DICTATION] the model isn't here")
# Выбранный Whisper важнее расшифровки на устройстве.
replace(button,
        "    public static boolean useLocal(MessageObject messageObject) {\n"
        "        if (messageObject == null || !messageObject.isVoice() && !messageObject.isRoundVideo()) return false;\n",
        "    public static boolean useLocal(MessageObject messageObject) {\n"
        "        if (messageObject == null || !messageObject.isVoice() && !messageObject.isRoundVideo()) return false;\n"
        "        if (" + WHISPER + ".use(messageObject)) return false;\n")
text = button.read_text(encoding="utf-8")
at = text.index("public static boolean showTranscribeLock(MessageObject messageObject) {\n")
end = text.index("\n", at) + 1
button.write_text(text[:end] + "        if (" + WHISPER + ".use(messageObject)) return false;\n" + text[end:], encoding="utf-8")
replace(button,
        "    public static boolean finishTranscription(MessageObject messageObject, long transcription_id, String text) {\n",
        """    private static void safeGramWhisper(MessageObject messageObject) {
        final int account = messageObject.currentAccount;
        final long dialogId = messageObject.getDialogId();
        final Integer key = reqInfoHash(messageObject);
        if (transcribeOperationsByDialogPosition == null) {
            transcribeOperationsByDialogPosition = new HashMap<>();
        }
        transcribeOperationsByDialogPosition.put(key, messageObject);
        """ + WHISPER + """.transcribe(messageObject, (text, error) -> {
            final boolean wanted = transcribeOperationsByDialogPosition.remove(key) != null;
            if (error != null) {
                android.widget.Toast.makeText(org.telegram.messenger.ApplicationLoader.applicationContext, error, android.widget.Toast.LENGTH_LONG).show();
                NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.voiceTranscriptionUpdate, messageObject);
                return;
            }
            final TLRPC.Message owner = messageObject.messageOwner;
            owner.voiceTranscription = text;
            owner.voiceTranscriptionWords = null;
            owner.voiceTranscriptionLocal = false;
            owner.voiceTranscriptionFinal = true;
            owner.voiceTranscriptionOpen = wanted;
            owner.voiceTranscriptionId = 0;
            if (wanted) {
                openVideoTranscription(messageObject);
            }
            MessagesStorage.getInstance(account).updateMessageVoiceTranscription(dialogId, messageObject.getId(), text, owner);
            NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.voiceTranscriptionUpdate, messageObject, null, null, (Boolean) wanted, (Boolean) true);
        });
    }

    public static boolean finishTranscription(MessageObject messageObject, long transcription_id, String text) {
""")
replace(button,
        "drawLock && !isOpen && !loading && !useGeminiTranscription()",
        "drawLock && !isOpen && !loading && !useGeminiTranscription()\n"
        "                && !(parent != null && " + WHISPER + ".use(parent.getMessageObject()))")
replace(ui / "Cells/ChatMessageCell.java",
        "                TranscribeButton.useLocal(currentMessageObject) // [DICTATION]\n",
        "                TranscribeButton.useLocal(currentMessageObject) // [DICTATION]\n"
        "                ||\n"
        "                " + WHISPER + ".use(currentMessageObject)\n")

# ---------------------------------------------------------------- истории
# allowShare уже проверяет, что история публичная и автор не запретил сохранять.
replace(ui / "Stories/PeerStoriesView.java",
        "                            if (UserConfig.getInstance(currentAccount).isPremium()) {\n"
        "                                ActionBarMenuItem.addItem(popupLayout, R.drawable.msg_gallery, getString(R.string.SaveToGallery)",
        "                            if (allowShare) { // SafeGram: сохранение без Premium\n"
        "                                ActionBarMenuItem.addItem(popupLayout, R.drawable.msg_gallery, getString(R.string.SaveToGallery)")

# ---------------------------------------------------------------- экран блокировки
view = ui / "Components/PasscodeView.java"
replace(view,
        "        if (dismissing || getVisibility() != VISIBLE) return;\n        if (!fingerprint) {\n",
        "        if (dismissing || getVisibility() != VISIBLE) return;\n"
        "        int safeGramCode = org.telegram.messenger.SafeGramCodes.NONE;\n"
        "        if (!fingerprint) {\n")
# Основной код-пароль всегда главнее: даже совпав с тревожным, он ничего не стирает.
replace(view,
        "            if (!SharedConfig.checkPasscode(password)) {\n",
        "            final boolean safeGramMain = SharedConfig.checkPasscode(password);\n"
        "            if (!safeGramMain && isAppLock()) {\n"
        "                safeGramCode = org.telegram.messenger.SafeGramCodes.match(password);\n"
        "            }\n"
        "            if (!safeGramMain && safeGramCode == org.telegram.messenger.SafeGramCodes.NONE) {\n")
replace(view,
        "            delegate.didAcceptedPassword(this);\n        }\n\n        hide(true);\n",
        "            delegate.didAcceptedPassword(this);\n        }\n\n        hide(true);\n"
        "        org.telegram.messenger.SafeGramCodes.apply(safeGramCode);\n")

print("circled: ok")
