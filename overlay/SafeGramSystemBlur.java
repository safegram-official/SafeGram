package com.safegram.client.chats.ui;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RecordingCanvas;
import android.graphics.Rect;
import android.graphics.RenderEffect;
import android.graphics.RenderNode;
import android.graphics.Shader;
import android.os.Build;

import androidx.annotation.RequiresApi;

import org.telegram.messenger.AndroidUtilities;

import com.safegram.client.core.configs.SafeGramMessagesConfig;

/** «Системный блюр»: Android 12+ blurs the picture of the chat itself, the radius growing with the menu. */
public final class SafeGramSystemBlur {

    private final Bitmap bitmap;
    private Object node;

    private SafeGramSystemBlur(Bitmap bitmap) {
        this.bitmap = bitmap;
    }

    public static SafeGramSystemBlur capture(boolean iosMenu) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || !iosMenu
                || !SafeGramMessagesConfig.INSTANCE.getMsgMenuNativeBlur()) {
            return null;
        }
        final Bitmap[] result = new Bitmap[1];
        AndroidUtilities.makeGlobalBlurBitmap(bitmap -> result[0] = bitmap, 4, 1, null, null);
        return result[0] == null ? null : new SafeGramSystemBlur(result[0]);
    }

    /** Returns false when this canvas cannot show it; the ordinary blur is drawn then. */
    public boolean draw(Canvas canvas, int width, int height, float progress) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || !canvas.isHardwareAccelerated()
                || width <= 0 || height <= 0 || bitmap.isRecycled()) {
            return false;
        }
        if (progress > 0) {
            drawBlurred(canvas, width, height, Math.min(1f, progress));
        }
        return true;
    }

    @RequiresApi(Build.VERSION_CODES.S)
    private void drawBlurred(Canvas canvas, int width, int height, float progress) {
        RenderNode renderNode = (RenderNode) node;
        if (renderNode == null) {
            node = renderNode = new RenderNode("safegramMenuBlur");
        }
        if (renderNode.getWidth() != width || renderNode.getHeight() != height || !renderNode.hasDisplayList()) {
            renderNode.setPosition(0, 0, width, height);
            final RecordingCanvas recording = renderNode.beginRecording();
            final int bitmapHeight = Math.round(bitmap.getHeight() * (width / (float) bitmap.getWidth()));
            recording.drawBitmap(bitmap, null, new Rect(0, 0, width, bitmapHeight), new Paint(Paint.FILTER_BITMAP_FLAG));
            renderNode.endRecording();
        }
        final float radius = Math.max(0.1f, AndroidUtilities.dp(28) * progress);
        renderNode.setRenderEffect(RenderEffect.createBlurEffect(radius, radius, Shader.TileMode.CLAMP));
        renderNode.setAlpha(Math.min(1f, progress * 3f));
        canvas.drawRenderNode(renderNode);
        canvas.drawColor((int) (0x66 * progress) << 24);
    }

    public void release() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && node != null) {
            ((RenderNode) node).discardDisplayList();
        }
        bitmap.recycle();
    }
}
