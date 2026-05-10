/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\coordinate.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:19:30
 * @Desc    : 坐标转换工具
 */

let videoElement = null;

export function setVideoElement(video) {
    videoElement = video;
}

export function backendToScreen(normalizedX, normalizedY) {
    if (!videoElement || !videoElement.videoWidth) return { x: 0, y: 0 };

    const videoW = videoElement.videoWidth;
    const videoH = videoElement.videoHeight;
    const rect = videoElement.getBoundingClientRect();

    const cropSize = Math.min(videoW, videoH);
    const cropX = (videoW - cropSize) / 2;
    const cropY = (videoH - cropSize) / 2;

    const scale = Math.max(rect.width / videoW, rect.height / videoH);
    const renderW = videoW * scale;
    const renderH = videoH * scale;

    const offsetX = (rect.width - renderW) / 2;
    const offsetY = (rect.height - renderH) / 2;

    const vx = cropX + normalizedX * cropSize;
    const vy = cropY + normalizedY * cropSize;
    const screenX = rect.left + offsetX + vx * scale;
    const screenY = rect.top + offsetY + vy * scale;

    return { x: screenX, y: screenY };
}