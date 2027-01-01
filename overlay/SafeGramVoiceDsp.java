package org.telegram.messenger;

import java.util.Random;

/**
 * Эффекты изменения голоса для 16-битного PCM. Чистая Java без Android,
 * чтобы звук можно было проверить на компьютере.
 * Один объект обслуживает одну запись: он помнит хвост эха и фазу.
 */
public final class SafeGramVoiceDsp {

    public static final int OFF = 0;
    public static final int SPEED = 1;
    public static final int ROBOT = 2;
    public static final int ALIEN = 3;
    public static final int HOARSE = 4;
    public static final int MODULATION = 5;
    public static final int CHILD = 6;
    public static final int MOUSE = 7;
    public static final int MAN = 8;
    public static final int WOMAN = 9;
    public static final int MONSTER = 10;
    public static final int ECHO = 11;
    public static final int NOISE = 12;
    public static final int HELIUM = 13;
    public static final int HEXAFLUORIDE = 14;
    public static final int CAVE = 15;

    public static final String[] NAMES = {
            "Отключено", "Скорость (быстрая)", "Робот", "Инопланетянин", "Охриплость", "Модуляция",
            "Ребёнок", "Мышь", "Мужчина", "Женщина", "Монстр", "Эхо", "Шум", "Гелий", "Гексафторид", "Пещера"
    };

    /** Во сколько раз ускоряется речь в режиме «Скорость». */
    public static final double SPEED_RATE = 1.4;

    private final int effect;
    private final int channels;
    private final int rate;
    private final Channel[] state;

    public SafeGramVoiceDsp(int effect, int channels, int rate) {
        this.effect = effect < 0 || effect >= NAMES.length ? OFF : effect;
        this.channels = Math.max(1, channels);
        this.rate = Math.max(8000, rate);
        state = new Channel[this.channels];
        for (int c = 0; c < this.channels; c++) {
            state[c] = new Channel(c);
        }
    }

    public int effect() {
        return effect;
    }

    /**
     * Обрабатывает чередующиеся по каналам отсчёты на месте.
     *
     * @param samples отсчёты всех каналов подряд
     * @param count   сколько из них заполнено
     * @return сколько отсчётов осталось (меньше только у «Скорости»)
     */
    public int process(short[] samples, int count) {
        if (effect == OFF || count <= 0) {
            return count;
        }
        if (effect == SPEED) {
            return speed(samples, count);
        }
        int frames = count / channels;
        for (int f = 0; f < frames; f++) {
            for (int c = 0; c < channels; c++) {
                int index = f * channels + c;
                samples[index] = clip(state[c].next(samples[index]));
            }
        }
        return count;
    }

    /** Прореживает запись с линейной интерполяцией, позиция переносится между блоками. */
    private int speed(short[] samples, int count) {
        int frames = count / channels;
        int written = 0;
        // Читаем из копии: запись идёт в тот же массив и догоняет чтение.
        short[] input = java.util.Arrays.copyOf(samples, count);
        for (int c = 0; c < channels; c++) {
            Channel s = state[c];
            // Позиция -1 соответствует последнему отсчёту прошлого блока.
            double position = s.position;
            int out = 0;
            short previous = s.last;
            short last = frames > 0 ? input[(frames - 1) * channels + c] : previous;
            while (position < frames - 1) {
                int i = (int) Math.floor(position);
                double fraction = position - i;
                short a = i < 0 ? previous : input[i * channels + c];
                short b = input[(i + 1) * channels + c];
                samples[out * channels + c] = clip(a + (b - a) * fraction);
                out++;
                position += SPEED_RATE;
            }
            s.position = position - frames;
            s.last = last;
            if (c == 0) written = out;
        }
        return written * channels;
    }

    private static short clip(double value) {
        if (value > 32767) return 32767;
        if (value < -32768) return -32768;
        return (short) value;
    }

    private final class Channel {
        // Сдвиг высоты: две читающие головки по кольцевому буферу.
        private final float[] ring = new float[1 << 14];
        private int write;
        private double grain;
        // Эхо и пещера.
        private final float[] delay;
        private int delayPos;
        private double phase;
        private double envelope;
        private double lowNoise;
        private final Random random;
        // «Скорость».
        double position;
        short last;

        Channel(int index) {
            delay = new float[rate];
            random = new Random(7 + index);
        }

        double next(short input) {
            switch (effect) {
                case CHILD:
                    return shift(input, 1.35);
                case MOUSE:
                    return shift(input, 1.8);
                case MAN:
                    return shift(input, 0.82);
                case WOMAN:
                    return shift(input, 1.22);
                case MONSTER:
                    return shift(input, 0.62) * 1.15;
                case HELIUM:
                    return shift(input, 1.6);
                case HEXAFLUORIDE:
                    return shift(input, 0.52) * 1.1;
                case ROBOT:
                    // Короткая гребёнка даёт металлический тон.
                    return comb(input, 0.009, 0.75) * (0.75 + 0.25 * oscillator(55));
                case ALIEN:
                    return shift(input, 1.25) * oscillator(130) * 1.4;
                case HOARSE:
                    return hoarse(input);
                case MODULATION:
                    return vibrato(input, 5, 0.004);
                case ECHO:
                    return echo(input, 0.5, 0.7);
                case NOISE:
                    return input * 0.9 + (random.nextDouble() * 2 - 1) * 1600;
                case CAVE:
                    return cave(input);
                default:
                    return input;
            }
        }

        private double oscillator(double hertz) {
            phase += 2 * Math.PI * hertz / rate;
            if (phase > 2 * Math.PI) phase -= 2 * Math.PI;
            return Math.sin(phase);
        }

        private double readRing(double back) {
            double at = write - back;
            int i = (int) Math.floor(at);
            double fraction = at - i;
            float a = ring[i & (ring.length - 1)];
            float b = ring[(i + 1) & (ring.length - 1)];
            return a + (b - a) * fraction;
        }

        /** Меняет высоту голоса, не меняя длительность. */
        private double shift(short input, double factor) {
            ring[write & (ring.length - 1)] = input;
            int window = rate * 30 / 1000;
            grain += (1 - factor) / window;
            grain -= Math.floor(grain);
            double second = grain + 0.5;
            second -= Math.floor(second);
            double first = readRing(grain * window + 2) * Math.sin(Math.PI * grain);
            double other = readRing(second * window + 2) * Math.sin(Math.PI * second);
            write++;
            return first + other;
        }

        private double comb(short input, double seconds, double feedback) {
            int length = (int) (rate * seconds);
            double out = input + delay[delayPos] * feedback;
            delay[delayPos] = (float) out;
            delayPos = (delayPos + 1) % length;
            return out * 0.6;
        }

        private double echo(short input, double seconds, double level) {
            int length = (int) (rate * seconds);
            double old = delay[delayPos];
            delay[delayPos] = (float) (input + old * level * 0.5);
            delayPos = (delayPos + 1) % length;
            return input + old * level;
        }

        private double cave(short input) {
            int size = delay.length;
            double out = input * 0.75
                    + delay[(delayPos - (int) (rate * 0.097) + size) % size] * 0.35
                    + delay[(delayPos - (int) (rate * 0.151) + size) % size] * 0.25
                    + delay[(delayPos - (int) (rate * 0.233) + size) % size] * 0.2;
            delay[delayPos] = (float) out;
            delayPos = (delayPos + 1) % size;
            return out;
        }

        private double hoarse(short input) {
            envelope = Math.max(Math.abs((double) input), envelope * 0.995);
            lowNoise += ((random.nextDouble() * 2 - 1) - lowNoise) * 0.35;
            // Шум следует за громкостью голоса: в тишине его нет.
            return input * (1 + lowNoise * 1.2) + lowNoise * envelope * 0.35;
        }

        private double vibrato(short input, double hertz, double depth) {
            ring[write & (ring.length - 1)] = input;
            double back = rate * depth * (1 + oscillator(hertz)) + 2;
            double out = readRing(back);
            write++;
            return out;
        }
    }
}
