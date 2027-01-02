package org.telegram.messenger;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** Правила без Android: их можно проверить обычным тестом. */
public final class SafeGramRules {

    private SafeGramRules() {}

    public static final int[] LOCK_TIMEOUTS = {0, 10, 30, 60, 120, 300};
    public static final String[] LOCK_TIMEOUT_NAMES = {"Всегда", "10 сек", "30 сек", "1 мин", "2 мин", "5 мин"};

    public static final int AUTO_REPLY_MAX_AGE = 10 * 60;
    public static final int AUTO_REPLY_PAUSE = 60 * 60;
    public static final int AUTO_REPLY_AFTER_OWN = 10 * 60;

    public static int lockTimeoutIndex(int seconds) {
        for (int i = 0; i < LOCK_TIMEOUTS.length; i++) {
            if (LOCK_TIMEOUTS[i] == seconds) return i;
        }
        return 0;
    }

    /**
     * Действует ли ещё последний отпечаток. Пара секунд есть даже при «Всегда»:
     * иначе экран, открытый сразу после отпечатка, спросил бы его снова.
     */
    public static boolean unlockStillValid(long nowMs, long unlockedAtMs, int timeoutSeconds) {
        if (unlockedAtMs <= 0) return false;
        long passed = nowMs - unlockedAtMs;
        return passed >= 0 && passed < Math.max(2000L, timeoutSeconds * 1000L);
    }

    /** Все времена в секундах. */
    public static boolean shouldAutoReply(long now, long messageDate, long lastReplyAt, long lastOwnAt) {
        return now - messageDate <= AUTO_REPLY_MAX_AGE
                && (lastReplyAt == 0 || now - lastReplyAt >= AUTO_REPLY_PAUSE)
                && (lastOwnAt == 0 || now - lastOwnAt >= AUTO_REPLY_AFTER_OWN);
    }

    /** Служебные аккаунты Telegram: коды входа, уведомления. Им не отвечаем. */
    public static boolean isServiceAccount(long id) {
        return id == 777000 || id == 333000 || id == 42777 || id == 489000;
    }

    public static String hashCode(String code, byte[] salt) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            digest.update(salt);
            digest.update(code.getBytes(StandardCharsets.UTF_8));
            digest.update(salt);
            return hex(salt) + ":" + hex(digest.digest());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    public static boolean codeMatches(String stored, String code) {
        if (stored == null || code == null || code.isEmpty()) return false;
        int split = stored.indexOf(':');
        if (split <= 0 || split % 2 != 0) return false;
        byte[] salt = new byte[split / 2];
        for (int i = 0; i < salt.length; i++) {
            salt[i] = (byte) Integer.parseInt(stored.substring(i * 2, i * 2 + 2), 16);
        }
        return MessageDigest.isEqual(hashCode(code, salt).getBytes(StandardCharsets.US_ASCII),
                stored.getBytes(StandardCharsets.US_ASCII));
    }

    private static String hex(byte[] bytes) {
        StringBuilder out = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            out.append(Character.forDigit((b >> 4) & 15, 16)).append(Character.forDigit(b & 15, 16));
        }
        return out.toString();
    }

    /** Account ID из панели Cloudflare: 32 знака 0-9, a-f. */
    public static boolean isCloudflareAccountId(String value) {
        return value != null && value.matches("[0-9a-fA-F]{32}");
    }

    public static boolean isCloudflareToken(String value) {
        return value != null && value.matches("[A-Za-z0-9_.\\-]{20,200}");
    }

    public static String whisperUrl(String accountId) {
        return "https://api.cloudflare.com/client/v4/accounts/" + accountId
                + "/ai/run/@cf/openai/whisper-large-v3-turbo";
    }

    /** Понятное объяснение ответа Cloudflare; токен сюда не попадает. */
    public static String whisperError(int status) {
        if (status == 401 || status == 403) return "Cloudflare не принял токен. Проверьте учётные данные.";
        if (status == 404) return "Cloudflare не нашёл аккаунт. Проверьте Account ID.";
        if (status == 413) return "Запись слишком большая для расшифровки.";
        if (status == 429) return "Лимит Cloudflare исчерпан. Попробуйте позже.";
        return "Ошибка Cloudflare (код " + status + ").";
    }

    /**
     * Приглашение или рекламная ссылка: вход в чат или папку по приглашению
     * и запуск бота с параметром.
     */
    public static boolean isInviteOrPromoLink(String link) {
        if (link == null) return false;
        String text = link.trim();
        String lower = text.toLowerCase(java.util.Locale.ROOT);
        int query = lower.indexOf('?');
        String path = query < 0 ? lower : lower.substring(0, query);
        boolean start = query >= 0 && ("&" + lower.substring(query + 1))
                .matches(".*&(start|startapp|startgroup|startchannel)(=|&|$).*");
        if (path.startsWith("tg:")) {
            String command = path.substring(3).replaceFirst("^//", "");
            if (command.startsWith("join") || command.startsWith("addlist")) return true;
            return start;
        }
        java.util.regex.Matcher web = java.util.regex.Pattern
                .compile("^(?:https?://)?(?:www\\.)?(?:([a-z0-9_]+)\\.)?(?:t\\.me|telegram\\.me|telegram\\.dog)(/.*)?$")
                .matcher(path);
        if (!web.matches()) return false;
        String rest = web.group(2) == null ? "" : web.group(2);
        if (rest.startsWith("/joinchat/") || rest.startsWith("/addlist/")) return true;
        // «+» и только цифры — это номер телефона, а не приглашение.
        if ((rest.startsWith("/+") || rest.startsWith("/%2b") || rest.startsWith("/ "))
                && !rest.substring(rest.startsWith("/%2b") ? 4 : 2).matches("[0-9]+/?")) {
            return true;
        }
        return start;
    }

    public static final long PRICE_LIFETIME_MS = 60 * 60 * 1000L;

    /** True when a saved price is older than an hour or the clock went back. */
    public static boolean priceExpired(long now, long savedAt) {
        return savedAt <= 0 || now < savedAt || now - savedAt >= PRICE_LIFETIME_MS;
    }

    /** The price in GRAM, or null while Telegram has not sent a rate (3.0 is the built-in placeholder). */
    public static String gramAmount(double usd, double usdPerGram) {
        if (!(usdPerGram > 0) || usdPerGram == 3.0 || Double.isInfinite(usdPerGram)) return null;
        return String.format(java.util.Locale.US, "%.2f", usd / usdPerGram);
    }

    /** «N человек уже поддержали проект» with the right Russian endings. */
    public static String supporters(int count) {
        int last = count % 10;
        int lastTwo = count % 100;
        if (last == 1 && lastTwo != 11) return count + " человек уже поддержал проект";
        if (last >= 2 && last <= 4 && (lastTwo < 12 || lastTwo > 14)) return count + " человека уже поддержали проект";
        return count + " человек уже поддержали проект";
    }
}
