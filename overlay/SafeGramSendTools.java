package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;

/** Подтверждения перед отправкой и удаление метаданных из фото, отправляемых файлом. */
public final class SafeGramSendTools {

    public static final String CONFIRM_STICKER = "confirm_sticker";
    public static final String CONFIRM_GIF = "confirm_gif";
    public static final String STRIP_METADATA = "strip_metadata";

    private static final int MAX_JPEG = 40 * 1024 * 1024;

    private static SharedPreferences prefs() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_extras", Context.MODE_PRIVATE);
    }

    public static boolean get(String key) {
        return prefs().getBoolean(key, false);
    }

    public static void set(String key, boolean value) {
        prefs().edit().putBoolean(key, value).apply();
    }

    /**
     * Копия JPEG без EXIF, XMP, IPTC, комментариев и «хвоста» после картинки.
     * Возвращает null, если настройка выключена, это не JPEG или файл разобрать не удалось.
     */
    public static String cleanCopy(String path, File cacheDir) {
        if (!get(STRIP_METADATA) || path == null || cacheDir == null) return null;
        String lower = path.toLowerCase();
        if (!lower.endsWith(".jpg") && !lower.endsWith(".jpeg")) return null;
        File source = new File(path);
        long length = source.length();
        if (length < 4 || length > MAX_JPEG) return null;
        try {
            byte[] data = new byte[(int) length];
            try (RandomAccessFile in = new RandomAccessFile(source, "r")) {
                in.readFully(data);
            }
            byte[] clean = strip(data);
            if (clean == null) return null;
            File dir = new File(cacheDir, "safegram_clean/" + System.nanoTime());
            if (!dir.mkdirs()) return null;
            File target = new File(dir, source.getName());
            try (OutputStream out = new BufferedOutputStream(new FileOutputStream(target))) {
                out.write(clean);
            }
            return target.getAbsolutePath();
        } catch (IOException | RuntimeException e) {
            FileLog.e(e);
            return null;
        }
    }

    static byte[] strip(byte[] d) {
        if (d.length < 4 || u(d, 0) != 0xFF || u(d, 1) != 0xD8) return null;
        ByteArrayOutputStream out = new ByteArrayOutputStream(d.length);
        ByteArrayOutputStream body = new ByteArrayOutputStream(d.length);
        int orientation = 1;
        int i = 2;
        while (i + 1 < d.length) {
            if (u(d, i) != 0xFF) return null;
            int marker = u(d, i + 1);
            if (marker == 0xFF) {
                i++;
                continue;
            }
            if (marker == 0xD9) {
                body.write(0xFF);
                body.write(0xD9);
                out.write(0xFF);
                out.write(0xD8);
                if (orientation > 1 && orientation <= 8) writeOrientation(out, orientation);
                byte[] rest = body.toByteArray();
                out.write(rest, 0, rest.length);
                return out.toByteArray();
            }
            if (i + 3 >= d.length) return null;
            int size = (u(d, i + 2) << 8) | u(d, i + 3);
            int end = i + 2 + size;
            if (size < 2 || end > d.length) return null;
            boolean keep;
            if (marker == 0xE1) {
                int found = readOrientation(d, i + 4, end);
                if (found != 0) orientation = found;
                keep = false;
            } else if (marker == 0xE2) {
                keep = startsWith(d, i + 4, end, "ICC_PROFILE");
            } else if (marker >= 0xE3 && marker <= 0xEF) {
                keep = marker == 0xEE;
            } else {
                keep = marker != 0xFE;
            }
            if (keep) body.write(d, i, end - i);
            i = end;
            if (marker == 0xDA) {
                // Сжатые данные идут до следующего настоящего маркера.
                int j = i;
                while (j + 1 < d.length) {
                    int next = u(d, j + 1);
                    if (u(d, j) == 0xFF && next != 0x00 && next != 0xFF && (next < 0xD0 || next > 0xD7)) break;
                    j++;
                }
                if (j + 1 >= d.length) return null;
                body.write(d, i, j - i);
                i = j;
            }
        }
        return null;
    }

    private static int readOrientation(byte[] d, int start, int end) {
        if (!startsWith(d, start, end, "Exif\0\0")) return 0;
        int tiff = start + 6;
        if (tiff + 8 > end) return 0;
        boolean little = d[tiff] == 'I';
        long offset = number(d, tiff + 4, 4, little);
        if (offset < 8 || tiff + offset + 2 > end) return 0;
        int ifd = (int) (tiff + offset);
        int count = (int) number(d, ifd, 2, little);
        for (int k = 0; k < count; k++) {
            int entry = ifd + 2 + k * 12;
            if (entry + 12 > end) return 0;
            if (number(d, entry, 2, little) == 0x0112) return (int) number(d, entry + 8, 2, little);
        }
        return 0;
    }

    /** Без этого тега повёрнутые снимки показывались бы боком. */
    private static void writeOrientation(ByteArrayOutputStream out, int orientation) {
        byte[] head = {
                (byte) 0xFF, (byte) 0xE1, 0, 34, 'E', 'x', 'i', 'f', 0, 0,
                'M', 'M', 0, 42, 0, 0, 0, 8,
                0, 1, 0x01, 0x12, 0, 3, 0, 0, 0, 1, 0, (byte) orientation, 0, 0,
                0, 0, 0, 0
        };
        out.write(head, 0, head.length);
    }

    private static long number(byte[] d, int at, int bytes, boolean little) {
        long value = 0;
        for (int k = 0; k < bytes; k++) {
            value = (value << 8) | u(d, little ? at + bytes - 1 - k : at + k);
        }
        return value;
    }

    private static boolean startsWith(byte[] d, int start, int end, String text) {
        byte[] t = text.getBytes(StandardCharsets.US_ASCII);
        if (start + t.length > end) return false;
        for (int k = 0; k < t.length; k++) {
            if (d[start + k] != t[k]) return false;
        }
        return true;
    }

    private static int u(byte[] d, int i) {
        return d[i] & 0xFF;
    }

    private SafeGramSendTools() {
    }
}
