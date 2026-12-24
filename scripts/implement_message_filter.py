#!/usr/bin/env python3
"""Install the first SafeGram message-filter engine into the pinned Cherrygram tree.

The script is intentionally bound to the exact source layout used by SafeGram's
reproducible build. It fails closed if upstream moves the integration points.
"""

from __future__ import annotations

import sys
from pathlib import Path


HELPER = r'''/**
 * SafeGram local message filtering.
 *
 * The feature only changes the local presentation of messages. It does not
 * alter Telegram read receipts, online state, typing state, or server data.
 *
 * Cherrygram-derived source; see the upstream license and ADDITIONAL_TERMS.md.
 */

package uz.unnarsx.cherrygram.chats.filters

import android.app.Activity
import org.telegram.messenger.ApplicationLoader
import org.telegram.messenger.MessageObject
import org.telegram.messenger.MessagesController
import org.telegram.messenger.UserConfig
import org.telegram.tgnet.TLRPC
import uz.unnarsx.cherrygram.core.configs.CherrygramMessagesConfig
import java.util.Locale
import java.util.regex.Pattern

object MessagesFilterHelper {

    private const val EXCLUDED_CHATS_KEY = "excluded_for_filters"
    private const val MAX_RULES = 128
    private const val MAX_RULE_LENGTH = 160

    private data class MatchRange(val start: Int, val end: Int)
    private data class MatchResult(
        val ranges: List<MatchRange>,
        val transliterationMatch: Boolean
    )

    @Volatile
    private var cachedRawRules: String? = null

    @Volatile
    private var cachedRules: List<String> = emptyList()

    private fun preferences() = ApplicationLoader.applicationContext
        .getSharedPreferences("mainconfig", Activity.MODE_PRIVATE)

    private fun rules(): List<String> {
        val raw = CherrygramMessagesConfig.msgFiltersElements
        if (cachedRawRules == raw) return cachedRules

        synchronized(this) {
            if (cachedRawRules == raw) return cachedRules

            val parsed = ArrayList<String>()
            var index = 0

            while (index < raw.length && parsed.size < MAX_RULES) {
                while (index < raw.length && (raw[index].isWhitespace() || raw[index] == ',')) {
                    index++
                }
                if (index >= raw.length) break

                val token = StringBuilder()
                if (raw[index] == '(') {
                    index++
                    while (index < raw.length && raw[index] != ')') {
                        token.append(raw[index])
                        index++
                    }
                    if (index < raw.length && raw[index] == ')') index++
                } else {
                    while (index < raw.length && !raw[index].isWhitespace() && raw[index] != ',') {
                        token.append(raw[index])
                        index++
                    }
                }

                val value = token.toString().trim()
                if (value.isNotEmpty() && value.length <= MAX_RULE_LENGTH) {
                    parsed.add(value)
                }
            }

            cachedRules = parsed
            cachedRawRules = raw
            return cachedRules
        }
    }

    private fun exactPattern(term: String): Pattern {
        val quoted = Pattern.quote(term)
        return Pattern.compile(
            "(?<![\\p{L}\\p{N}_])" + quoted + "(?![\\p{L}\\p{N}_])",
            Pattern.CASE_INSENSITIVE or Pattern.UNICODE_CASE
        )
    }

    private fun findRanges(text: String, term: String, exact: Boolean): List<MatchRange> {
        if (text.isEmpty() || term.isEmpty()) return emptyList()

        val result = ArrayList<MatchRange>()
        if (exact) {
            val matcher = exactPattern(term).matcher(text)
            while (matcher.find()) {
                result.add(MatchRange(matcher.start(), matcher.end()))
                if (result.size >= 64) break
            }
        } else {
            var from = 0
            while (from < text.length) {
                val start = text.indexOf(term, from, ignoreCase = true)
                if (start < 0) break
                val end = start + term.length
                result.add(MatchRange(start, end))
                if (result.size >= 64) break
                from = maxOf(end, start + 1)
            }
        }
        return result
    }

    private fun transliterate(value: String): String {
        val out = StringBuilder(value.length)
        for (original in value.lowercase(Locale.ROOT)) {
            out.append(
                when (original) {
                    'а' -> "a"
                    'б' -> "b"
                    'в' -> "v"
                    'г' -> "g"
                    'д' -> "d"
                    'е' -> "e"
                    'ё' -> "yo"
                    'ж' -> "zh"
                    'з' -> "z"
                    'и' -> "i"
                    'й' -> "y"
                    'к' -> "k"
                    'л' -> "l"
                    'м' -> "m"
                    'н' -> "n"
                    'о' -> "o"
                    'п' -> "p"
                    'р' -> "r"
                    'с' -> "s"
                    'т' -> "t"
                    'у' -> "u"
                    'ф' -> "f"
                    'х' -> "kh"
                    'ц' -> "ts"
                    'ч' -> "ch"
                    'ш' -> "sh"
                    'щ' -> "shch"
                    'ъ', 'ь' -> ""
                    'ы' -> "y"
                    'э' -> "e"
                    'ю' -> "yu"
                    'я' -> "ya"
                    else -> original.toString()
                }
            )
        }
        return out.toString()
    }

    private fun matchesText(source: String, term: String, exact: Boolean): Boolean {
        if (findRanges(source, term, exact).isNotEmpty()) return true
        if (!CherrygramMessagesConfig.msgFiltersDetectTranslit) return false

        val transliteratedSource = transliterate(source)
        val transliteratedTerm = transliterate(term)
        return findRanges(transliteratedSource, transliteratedTerm, exact).isNotEmpty()
    }

    private fun isExcluded(messageObject: MessageObject): Boolean {
        val owner = messageObject.messageOwner ?: return true
        val peer = owner.peer_id
        val controller = MessagesController.getInstance(messageObject.currentAccount)

        if (preferences().getStringSet(
                storageKey(EXCLUDED_CHATS_KEY, messageObject.currentAccount),
                emptySet()
            )?.contains(messageObject.getDialogId().toString()) == true
        ) {
            return true
        }

        if (CherrygramMessagesConfig.excludeUsers && peer is TLRPC.TL_peerUser) {
            return true
        }

        if (CherrygramMessagesConfig.excludeBots) {
            val sender = owner.from_id
            if (sender is TLRPC.TL_peerUser && controller.getUser(sender.user_id)?.bot == true) {
                return true
            }
        }

        if (CherrygramMessagesConfig.excludeGroups) {
            if (peer is TLRPC.TL_peerChat || messageObject.isFromGroup()) {
                return true
            }
            if (peer is TLRPC.TL_peerChannel && controller.getChat(peer.channel_id)?.megagroup == true) {
                return true
            }
        }

        if (CherrygramMessagesConfig.excludeChannels) {
            if (messageObject.isFromChannel()) return true
            if (peer is TLRPC.TL_peerChannel && controller.getChat(peer.channel_id)?.megagroup != true) {
                return true
            }
        }

        return false
    }

    private fun isEligible(messageObject: MessageObject): Boolean {
        val owner = messageObject.messageOwner ?: return false
        return owner.action == null &&
            owner !is TLRPC.TL_message_secret &&
            !messageObject.isSponsored()
    }

    fun shouldBlockMessage(messageObject: MessageObject): Boolean {
        if (!CherrygramMessagesConfig.enableMsgFilters ||
            !CherrygramMessagesConfig.msgFiltersHideFromBlocked ||
            !isEligible(messageObject)
        ) {
            return false
        }

        val sender = messageObject.messageOwner?.from_id ?: return false
        val senderId = MessageObject.getPeerId(sender)
        if (senderId == 0L) return false

        val controller = MessagesController.getInstance(messageObject.currentAccount)
        if (controller.totalBlockedCount < 0 && !controller.loadingBlockedPeers) {
            controller.getBlockedPeers(true)
        }
        return controller.blockePeers.get(senderId) != 0
    }

    private fun match(
        messageObject: MessageObject,
        displayedText: String,
        original: ArrayList<TLRPC.MessageEntity>?
    ): MatchResult {
        val found = ArrayList<MatchRange>()
        var transliterationMatch = false
        val exact = CherrygramMessagesConfig.msgFiltersMatchExactWord
        val filterRules = rules()

        for (term in filterRules) {
            val ranges = findRanges(displayedText, term, exact)
            found.addAll(ranges)

            if (ranges.isEmpty() && CherrygramMessagesConfig.msgFiltersDetectTranslit) {
                if (findRanges(transliterate(displayedText), transliterate(term), exact).isNotEmpty()) {
                    transliterationMatch = true
                }
            }

            if (found.size >= 64) break
        }

        if (CherrygramMessagesConfig.msgFiltersDetectEntities && original != null) {
            for (entity in original) {
                if (entity is TLRPC.TL_messageEntityTextUrl) {
                    val url = entity.url ?: continue
                    val matched = filterRules.any { term -> matchesText(url, term, exact) }
                    val start = entity.offset
                    val end = entity.offset + entity.length
                    if (matched && start >= 0 && end <= displayedText.length && end > start) {
                        found.add(MatchRange(start, end))
                    }
                }
            }
        }

        return MatchResult(found, transliterationMatch)
    }

    fun isFiltered(messageObject: MessageObject?): Boolean {
        if (messageObject == null ||
            !CherrygramMessagesConfig.enableMsgFilters ||
            !isEligible(messageObject) ||
            isExcluded(messageObject)
        ) {
            return false
        }
        if (shouldBlockMessage(messageObject)) return true

        val text = messageObject.messageText?.toString()
            ?: messageObject.messageOwner?.message
            ?: return false
        return match(messageObject, text, messageObject.messageOwner?.entities).let {
            it.ranges.isNotEmpty() || it.transliterationMatch
        }
    }

    fun addSpoilerEntities(messageObject: MessageObject): ArrayList<TLRPC.MessageEntity>? {
        return addSpoilerEntities(
            messageObject,
            messageObject.messageOwner?.entities,
            messageObject.messageText
        )
    }

    fun addSpoilerEntities(
        messageObject: MessageObject,
        original: ArrayList<TLRPC.MessageEntity>?,
        displayedText: CharSequence?
    ): ArrayList<TLRPC.MessageEntity>? {
        if (!CherrygramMessagesConfig.enableMsgFilters ||
            !isEligible(messageObject) ||
            isExcluded(messageObject)
        ) {
            return original
        }

        val text = displayedText?.toString() ?: return original
        if (text.isEmpty()) return original

        val blocked = shouldBlockMessage(messageObject)
        val matches = if (blocked) {
            MatchResult(emptyList(), false)
        } else {
            match(messageObject, text, original)
        }
        if (!blocked && matches.ranges.isEmpty() && !matches.transliterationMatch) {
            return original
        }

        val hideWholeMessage = blocked ||
            CherrygramMessagesConfig.msgFiltersHideAllUnderSpoiler ||
            CherrygramMessagesConfig.msgFiltersCollapseAutomatically

        val ranges = if (hideWholeMessage || matches.transliterationMatch) {
            listOf(MatchRange(0, text.length))
        } else {
            matches.ranges
        }

        if (ranges.isEmpty()) return original

        val result = ArrayList<TLRPC.MessageEntity>()
        if (original != null) result.addAll(original)

        for (range in ranges.distinctBy { it.start to it.end }) {
            if (range.start < 0 || range.end > text.length || range.end <= range.start) continue
            val overlapsExisting = result.any { entity ->
                entity is TLRPC.TL_messageEntitySpoiler &&
                    entity.offset < range.end &&
                    entity.offset + entity.length > range.start
            }
            if (overlapsExisting) continue

            result.add(TLRPC.TL_messageEntitySpoiler().apply {
                offset = range.start
                length = range.end - range.start
            })
        }

        return if (result.size == (original?.size ?: 0)) original else result
    }

    fun spoilerText(messageObject: MessageObject, text: String): String {
        return text
    }

    fun getExcludedList(): String = EXCLUDED_CHATS_KEY

    fun getExcludedChatsCount(): Int {
        return getArrayList(EXCLUDED_CHATS_KEY, UserConfig.selectedAccount).size
    }

    private fun storageKey(key: String, account: Int): String {
        return "SafeGram_" + key + "_" + account
    }

    @JvmOverloads
    fun saveArrayList(list: ArrayList<String>, key: String, account: Int = UserConfig.selectedAccount) {
        preferences().edit()
            .putStringSet(storageKey(key, account), list.toSet())
            .apply()
    }

    @JvmOverloads
    fun getArrayList(key: String, account: Int = UserConfig.selectedAccount): ArrayList<String> {
        return ArrayList(
            preferences().getStringSet(storageKey(key, account), emptySet())?.toList() ?: emptyList()
        )
    }
}
'''

GET_ENTITIES_METHOD = '''    private ArrayList<TLRPC.MessageEntity> getSafeGramFilteredEntities(ArrayList<TLRPC.MessageEntity> entities) {
        return MessagesFilterHelper.INSTANCE.addSpoilerEntities(this, entities, messageText);
    }

    public ArrayList<TLRPC.MessageEntity> getEntities() {
        if (messageOwner == null) return null;
        if (summarized) {
            if (translated && messageOwner.translatedSummaryText != null) {
                return getSafeGramFilteredEntities(messageOwner.translatedSummaryText.entities);
            } else if (messageOwner.summaryText != null) {
                return getSafeGramFilteredEntities(messageOwner.summaryText.entities);
            }
            return null;
        }
        if (translated) {
            if (messageOwner.voiceTranscriptionOpen) {
                return getSafeGramFilteredEntities(messageOwner.translatedVoiceTranscription != null ? messageOwner.translatedVoiceTranscription.entities : null);
            } else {
                return getSafeGramFilteredEntities(messageOwner.translatedText != null ? messageOwner.translatedText.entities : null);
            }
        }
        return getSafeGramFilteredEntities(messageOwner.entities);
    }'''

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one {label}; found {count}. Refusing a partial patch.")
    return source.replace(old, new, 1)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: implement_message_filter.py <pinned-upstream-directory>")

    root = Path(sys.argv[1])
    helper_path = root / "TMessagesProj/src/main/java/uz/unnarsx/cherrygram/chats/filters/MessagesFilterHelper.kt"
    message_object_path = root / "TMessagesProj/src/main/java/org/telegram/messenger/MessageObject.java"

    if not helper_path.is_file() or not message_object_path.is_file():
        raise SystemExit("Pinned source layout is not the expected Cherrygram revision.")

    helper_path.write_text(HELPER, encoding="utf-8")

    message_source = message_object_path.read_text(encoding="utf-8")
    if "getSafeGramFilteredEntities(" in message_source:
        raise SystemExit("SafeGram message-filter integration appears to be already applied.")

    start_marker = "    public ArrayList<TLRPC.MessageEntity> getEntities() {"
    end_marker = "    public Spannable replaceAnimatedEmoji("
    start = message_source.find(start_marker)
    end = message_source.find(end_marker, start)
    if start < 0 or end < 0:
        raise SystemExit("Could not locate MessageObject.getEntities() integration point.")

    message_source = message_source[:start] + GET_ENTITIES_METHOD + "\n\n" + message_source[end:]

    blocked_method_anchor = '''    public boolean shouldBlockMessage() {
        if (messageBlocked == null) {
            messageBlocked = MessagesFilterHelper.INSTANCE.shouldBlockMessage(this);
        }
        return messageBlocked;
    }'''
    blocked_method_replacement = '''    public boolean shouldBlockMessage() {
        // Block state can change after the asynchronous blocked-peer list loads
        // or when the user changes filter settings. Recompute instead of caching.
        return MessagesFilterHelper.INSTANCE.shouldBlockMessage(this);
    }'''
    message_source = replace_once(
        message_source,
        blocked_method_anchor,
        blocked_method_replacement,
        "blocked-message cache method"
    )

    caption_anchor = '''        } else {
            captionSummarized = false;
            captionTranslated = false;
        }
        if (!isMediaEmpty()'''
    caption_replacement = '''        } else {
            captionSummarized = false;
            captionTranslated = false;
        }
        entities = MessagesFilterHelper.INSTANCE.addSpoilerEntities(this, entities, text);
        if (!isMediaEmpty()'''
    message_source = replace_once(
        message_source,
        caption_anchor,
        caption_replacement,
        "caption entity integration anchor"
    )

    message_object_path.write_text(message_source, encoding="utf-8")

    helper_text = helper_path.read_text(encoding="utf-8")
    if "fun addSpoilerEntities(" not in helper_text or "fun isFiltered(" not in helper_text:
        raise SystemExit("Message filter helper self-check failed.")
    if "getSafeGramFilteredEntities(" not in message_object_path.read_text(encoding="utf-8"):
        raise SystemExit("MessageObject integration self-check failed.")

    print("SafeGram local message-filter engine integrated: keyword matching, exact-word mode, transliteration, chat exclusions, blocked-sender handling, and local spoiler rendering.")


if __name__ == "__main__":
    main()
