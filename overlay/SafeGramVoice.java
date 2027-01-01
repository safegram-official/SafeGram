package org.telegram.messenger;

import android.content.Context;
import android.content.SharedPreferences;

import java.nio.ByteBuffer;

/** Выбранный эффект голоса и его применение к записи микрофона. */
public final class SafeGramVoice {

    /** Голосовые сообщения и кружки настраиваются отдельно. */
    public static final int MESSAGE = 0;
    public static final int VIDEO = 1;

    private static final Object[] sessions = new Object[2];
    private static final SafeGramVoiceDsp[] processors = new SafeGramVoiceDsp[2];
    private static final short[][] scratch = new short[2][];

    private SafeGramVoice() {
    }

    private static SharedPreferences preferences() {
        return ApplicationLoader.applicationContext.getSharedPreferences("safegram_voice", Context.MODE_PRIVATE);
    }

    public static int effect(int kind) {
        int value = preferences().getInt(kind == VIDEO ? "video" : "message", SafeGramVoiceDsp.OFF);
        return value < 0 || value >= SafeGramVoiceDsp.NAMES.length ? SafeGramVoiceDsp.OFF : value;
    }

    public static void setEffect(int kind, int effect) {
        preferences().edit().putInt(kind == VIDEO ? "video" : "message", effect).apply();
    }

    /**
     * Меняет голос в буфере на месте.
     *
     * @param session объект записи (AudioRecord): новый объект начинает эффект заново
     * @return новая длина в байтах
     */
    public static synchronized int apply(int kind, Object session, ByteBuffer buffer, int bytes, int channels, int rate) {
        try {
            if (sessions[kind] != session) {
                sessions[kind] = session;
                int effect = effect(kind);
                processors[kind] = effect == SafeGramVoiceDsp.OFF ? null : new SafeGramVoiceDsp(effect, channels, rate);
            }
            SafeGramVoiceDsp dsp = processors[kind];
            if (dsp == null || bytes < 2) {
                return bytes;
            }
            int count = bytes / 2;
            if (scratch[kind] == null || scratch[kind].length < count) {
                scratch[kind] = new short[count];
            }
            short[] samples = scratch[kind];
            // Абсолютные чтение и запись не сдвигают позицию буфера.
            for (int i = 0; i < count; i++) {
                samples[i] = buffer.getShort(i * 2);
            }
            int result = dsp.process(samples, count);
            if (result < channels) {
                result = Math.min(count, channels);
            }
            for (int i = 0; i < result; i++) {
                buffer.putShort(i * 2, samples[i]);
            }
            return result * 2;
        } catch (Throwable e) {
            // Эффект не должен срывать запись.
            FileLog.e(e);
            return bytes;
        }
    }
}
