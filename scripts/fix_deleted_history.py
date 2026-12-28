#!/usr/bin/env python3
"""Keeps the «deleted» marker after a chat is reopened.

The history patch stored deleted messages in safegram_deleted_messages but never
read them back into a chat: Telegram removes the row from messages_v2, so only a
message still held in memory kept its marker. This merges stored messages into
each loaded history page (display objects only, never written back to the cache).

A stored message the user deletes himself is forgotten, and stored messages are
purged together with cleared history. Runs after safegram_fixes.py.

Usage: fix_deleted_history.py <prepared-upstream-directory>
"""

from __future__ import annotations

import sys
from pathlib import Path

JAVA = "TMessagesProj/src/main/java/org/telegram"
STORAGE = f"{JAVA}/messenger/MessagesStorage.java"
CONTROLLER = f"{JAVA}/messenger/MessagesController.java"
CHAT = f"{JAVA}/ui/ChatActivity.java"

STORAGE_METHODS = '''    /** Stored deleted messages with minId <= mid <= maxId, newest first, with their senders. */
    public ArrayList<TLRPC.Message> getSafeGramDeletedInRange(long dialogId, int minId, int maxId, ArrayList<TLRPC.User> users, ArrayList<TLRPC.Chat> chats) {
        ArrayList<TLRPC.Message> result = new ArrayList<>();
        if (!SafeGramDeletedMessages.isEnabled() || DialogObject.isEncryptedDialog(dialogId) || minId > maxId) return result;
        CountDownLatch latch = new CountDownLatch(1);
        Runnable read = () -> {
            SQLiteCursor cursor = null;
            try {
                if (database == null) return;
                long oldestAllowed = System.currentTimeMillis() / 1000L - SafeGramDeletedMessages.getRetentionDays() * 86400L;
                cursor = database.queryFinalized("SELECT data FROM safegram_deleted_messages WHERE uid = " + dialogId +
                        " AND mid >= " + minId + " AND mid <= " + maxId + " AND deleted_at >= " + oldestAllowed +
                        " ORDER BY mid DESC LIMIT 200");
                ArrayList<Long> usersToLoad = new ArrayList<>();
                ArrayList<Long> chatsToLoad = new ArrayList<>();
                while (cursor.next()) {
                    NativeByteBuffer data = cursor.byteBufferValue(0);
                    if (data == null) continue;
                    try {
                        TLRPC.Message message = TLRPC.Message.TLdeserialize(data, data.readInt32(false), false);
                        if (message == null || message.action != null) continue;
                        message.readAttachPath(data, getUserConfig().clientUserId);
                        message.dialog_id = dialogId;
                        message.unread = false;
                        message.media_unread = false;
                        message.mentioned = false;
                        message.safegramDeleted = true;
                        addUsersAndChatsFromMessage(message, usersToLoad, chatsToLoad, null);
                        result.add(message);
                    } finally {
                        data.reuse();
                    }
                }
                if (!usersToLoad.isEmpty()) getUsersInternal(usersToLoad, users);
                if (!chatsToLoad.isEmpty()) getChatsInternal(TextUtils.join(",", chatsToLoad), chats);
            } catch (Exception e) {
                FileLog.e(e);
            } finally {
                if (cursor != null) cursor.dispose();
                latch.countDown();
            }
        };
        if (Thread.currentThread() == storageQueue) {
            read.run();
        } else {
            storageQueue.postRunnable(read);
            try {
                latch.await();
            } catch (InterruptedException e) {
                FileLog.e(e);
            }
        }
        return result;
    }

    /** The user deleted these himself: they must not come back. */
    public void forgetSafeGramDeletedMessages(long dialogId, ArrayList<Integer> messageIds) {
        if (dialogId == 0 || messageIds == null) return;
        String ids = buildSafeGramMessageIdList(messageIds);
        if (ids.isEmpty()) return;
        storageQueue.postRunnable(() -> {
            try {
                database.executeFast("DELETE FROM safegram_deleted_messages WHERE uid = " + dialogId + " AND mid IN (" + ids + ")").stepThis().dispose();
            } catch (Exception e) {
                FileLog.e(e);
            }
        });
    }

'''

# Runs right before the page is turned into display objects.
CONTROLLER_COLLECT = '''        final ArrayList<TLRPC.User> safeGramUsers = new ArrayList<>();
        final ArrayList<TLRPC.Chat> safeGramChats = new ArrayList<>();
'''

CONTROLLER_MERGE = '''        if (mode == 0 && needProcess && !DialogObject.isEncryptedDialog(dialogId) && (threadMessageId == 0 || isTopic)) {
            mergeSafeGramDeleted(objects, safeGramUsers, safeGramChats, usersDict, chatsDict, dialogId, max_id, offset_date, load_type, last_message_id, isCache, count, threadMessageId);
        }
'''

CONTROLLER_METHOD = '''    private void mergeSafeGramDeleted(ArrayList<MessageObject> objects, ArrayList<TLRPC.User> extraUsers, ArrayList<TLRPC.Chat> extraChats,
                                      LongSparseArray<TLRPC.User> usersDict, LongSparseArray<TLRPC.Chat> chatsDict,
                                      long dialogId, int max_id, int offset_date, int load_type, int last_message_id,
                                      boolean isCache, int count, long topicId) {
        int lower = Integer.MAX_VALUE;
        int upper = 0;
        HashSet<Integer> loaded = new HashSet<>();
        for (MessageObject object : objects) {
            int id = object.getId();
            if (id <= 0 || MessageObject.isEphemeral(object.messageOwner)) continue;
            loaded.add(id);
            lower = Math.min(lower, id);
            upper = Math.max(upper, id);
        }
        boolean newestPage = load_type == LOAD_BACKWARD && max_id == 0 && offset_date == 0;
        boolean shortServerPage = !isCache && objects.size() < count;
        if (loaded.isEmpty()) {
            if (isCache || !newestPage) return;
            lower = 1;
            upper = Integer.MAX_VALUE;
        } else {
            // Cover the gap between this page and the neighbouring one.
            if (load_type == LOAD_BACKWARD && max_id > 0) upper = Math.max(upper, max_id - 1);
            if (load_type == LOAD_FORWARD && max_id > 0) lower = Math.min(lower, max_id + 1);
            // Deletions after the last remaining message, or before the first one.
            if (newestPage || last_message_id > 0 && upper >= last_message_id || load_type == LOAD_FORWARD && shortServerPage) upper = Integer.MAX_VALUE;
            if (load_type == LOAD_BACKWARD && shortServerPage) lower = 1;
        }
        ArrayList<TLRPC.Message> stored = getMessagesStorage().getSafeGramDeletedInRange(dialogId, lower, upper, extraUsers, extraChats);
        if (stored.isEmpty()) return;
        for (TLRPC.User user : extraUsers) usersDict.put(user.id, user);
        for (TLRPC.Chat chat : extraChats) chatsDict.put(chat.id, chat);
        boolean ascending = objects.size() > 1 && objects.get(0).getId() > 0 && objects.get(0).getId() < objects.get(objects.size() - 1).getId();
        for (TLRPC.Message message : stored) {
            if (loaded.contains(message.id)) continue;
            if (topicId != 0 && MessageObject.getTopicId(currentAccount, message, true) != topicId) continue;
            int position = 0;
            while (position < objects.size()) {
                int id = objects.get(position).getId();
                if (id > 0 && (ascending ? id > message.id : id < message.id)) break;
                position++;
            }
            objects.add(position, new MessageObject(currentAccount, message, usersDict, chatsDict, true, false, false));
        }
    }

'''


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"{path}: expected one match, found {text.count(old)}: {old[:80]!r}")
    path.write_text(text.replace(old, new, 1))


def main() -> None:
    root = Path(sys.argv[1])
    storage, controller, chat = root / STORAGE, root / CONTROLLER, root / CHAT

    # Storage: read back, forget, purge with cleared history.
    replace_once(storage, "    public static class SafeGramDeletedMessage {",
                 STORAGE_METHODS + "    public static class SafeGramDeletedMessage {")
    replace_once(storage,
                 '                database.executeFast("UPDATE dialogs SET unread_count = 0, unread_count_i = 0 WHERE did = " + did).stepThis().dispose();\n'
                 '                database.executeFast("DELETE FROM messages_v2 WHERE uid = " + did).stepThis().dispose();\n',
                 '                database.executeFast("UPDATE dialogs SET unread_count = 0, unread_count_i = 0 WHERE did = " + did).stepThis().dispose();\n'
                 '                database.executeFast("DELETE FROM messages_v2 WHERE uid = " + did).stepThis().dispose();\n'
                 '                database.executeFast("DELETE FROM safegram_deleted_messages WHERE uid = " + did).stepThis().dispose();\n')

    # Controller: own deletions are forgotten, stored ones are merged into pages.
    anchor = ("            if (scheduled) {\n"
              "                getMessagesStorage().markMessagesAsDeleted(dialogId, messages, true, false, ChatActivity.MODE_SCHEDULED, 0);\n")
    replace_once(controller, anchor,
                 "            if (!scheduled && !quickReplies && !welcomeMessages) {\n"
                 "                getMessagesStorage().forgetSafeGramDeletedMessages(dialogId, messages);\n"
                 "            }\n" + anchor)
    replace_once(controller,
                 "        final ArrayList<MessageObject> objects = new ArrayList<>();\n"
                 "        final ArrayList<Integer> messagesToReload = new ArrayList<>();\n",
                 CONTROLLER_COLLECT +
                 "        final ArrayList<MessageObject> objects = new ArrayList<>();\n"
                 "        final ArrayList<Integer> messagesToReload = new ArrayList<>();\n")
    replace_once(controller, "        getFileLoader().checkMediaExistance(objects);\n        if (MessageObject.canCreateStripedThubms()) {",
                 CONTROLLER_MERGE + "        getFileLoader().checkMediaExistance(objects);\n        if (MessageObject.canCreateStripedThubms()) {")
    replace_once(controller,
                 "            putUsers(messagesRes.users, isCache);\n            putChats(messagesRes.chats, isCache);\n\n            if (messagesRes.animatedEmoji != null && needProcess) {",
                 "            putUsers(messagesRes.users, isCache);\n            putChats(messagesRes.chats, isCache);\n"
                 "            putUsers(safeGramUsers, true);\n            putChats(safeGramChats, true);\n\n"
                 "            if (messagesRes.animatedEmoji != null && needProcess) {")
    replace_once(controller, "    public void processLoadedMessages(TLRPC.messages_Messages messagesRes, int resCount,",
                 CONTROLLER_METHOD + "    public void processLoadedMessages(TLRPC.messages_Messages messagesRes, int resCount,")

    # Chat: the extra rows must not change the «is there more history» decisions.
    replace_once(chat, "        int count = (Integer) args[1];\n        int fnid = (Integer) args[4];\n",
                 "        int safeGramRestoredCount = 0;\n"
                 "        for (int a = 0; a < messArr.size(); a++) {\n"
                 "            if (messArr.get(a).messageOwner.safegramDeleted) safeGramRestoredCount++;\n"
                 "        }\n"
                 "        final int safeGramRestored = safeGramRestoredCount;\n"
                 "        int count = (Integer) args[1] + safeGramRestored;\n"
                 "        int fnid = (Integer) args[4];\n")
    replace_once(chat,
                 "                if (mid > loaded_max_id) {\n                    afterMax++;",
                 "                if (message.messageOwner.safegramDeleted) continue;\n"
                 "                if (mid > loaded_max_id) {\n                    afterMax++;")
    replace_once(chat, "                num = count / 2;\n            }\n            if (hasMaxId) {",
                 "                num = (count - safeGramRestored) / 2;\n            }\n            if (hasMaxId) {")
    replace_once(chat, "afterMax < count - num) {", "afterMax < count - safeGramRestored - num) {")

    print("SafeGram deleted-message history now survives reopening a chat.")


if __name__ == "__main__":
    main()
