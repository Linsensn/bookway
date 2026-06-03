/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\camera.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:19:08
 * @Desc    : 截图、压缩、设备ID
 */

export { getDeviceId } from '../../js/utils/device.js';

const MAX_IMAGE_LONG_SIDE = 1280;
const MAX_IMAGE_BYTES = 150 * 1024;
const MIN_JPEG_QUALITY = 0.35;
const QUALITY_STEP = 0.08;
const RESIZE_STEP = 0.9;

function canvasToJpegBlob(canvas, quality) {
    return new Promise((resolve, reject) => {
        canvas.toBlob(blob => {
            if (blob) {
                resolve(blob);
            } else {
                reject(new Error('截图压缩失败'));
            }
        }, 'image/jpeg', quality);
    });
}

export async function captureImage(video) {
    const w = video.videoWidth;
    const h = video.videoHeight;
    if (!w || !h) {
        throw new Error('摄像头画面尚未就绪');
    }

    let scale = Math.min(1, MAX_IMAGE_LONG_SIDE / Math.max(w, h));
    let targetW = Math.round(w * scale);
    let targetH = Math.round(h * scale);
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');

    canvas.width = targetW;
    canvas.height = targetH;

    // 保留完整画面比例，适配 YOLO rect=True 的矩形训练，不做任何裁剪。
    ctx.drawImage(video, 0, 0, w, h, 0, 0, targetW, targetH);

    let quality = 0.86;
    let blob = await canvasToJpegBlob(canvas, quality);

    while (blob.size > MAX_IMAGE_BYTES && quality > MIN_JPEG_QUALITY) {
        quality = Math.max(MIN_JPEG_QUALITY, quality - QUALITY_STEP);
        blob = await canvasToJpegBlob(canvas, quality);
    }

    while (blob.size > MAX_IMAGE_BYTES && targetW > 320 && targetH > 320) {
        scale *= RESIZE_STEP;
        targetW = Math.round(w * scale);
        targetH = Math.round(h * scale);
        canvas.width = targetW;
        canvas.height = targetH;
        ctx.drawImage(video, 0, 0, w, h, 0, 0, targetW, targetH);
        blob = await canvasToJpegBlob(canvas, MIN_JPEG_QUALITY);
    }

    return blob;
}
