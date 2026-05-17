/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\camera.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:19:08
 * @Desc    : 截图、压缩、设备ID
 */

export function getDeviceId() {
    let id = localStorage.getItem('bookway_device_id');
    if (!id) {
        id = 'bookway_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('bookway_device_id', id);
    }
    return id;
}

export async function captureImage(video) {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');

    const w = video.videoWidth;
    const h = video.videoHeight;
    const size = Math.min(w, h);
    const sx = (w - size) / 2;
    const sy = (h - size) / 2;

    canvas.width = 1280;
    canvas.height = 1280;

    ctx.drawImage(video, sx, sy, size, size, 0, 0, 1280, 1280);

    let quality = 0.85;
    let blob;
    do {
        blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', quality));
        quality -= 0.1;
    } while (blob.size > 150 * 1024 && quality > 0.3);

    return blob;
}