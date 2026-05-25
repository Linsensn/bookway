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

export function getVideoDisplayRect() {
    if (!videoElement || !videoElement.videoWidth) {
        return { left: 0, top: 0, width: window.innerWidth, height: window.innerHeight };
    }

    const videoW = videoElement.videoWidth;
    const videoH = videoElement.videoHeight;
    const rect = videoElement.getBoundingClientRect();
    const scale = Math.min(rect.width / videoW, rect.height / videoH);
    const renderW = videoW * scale;
    const renderH = videoH * scale;

    return {
        left: rect.left + (rect.width - renderW) / 2,
        top: rect.top + (rect.height - renderH) / 2,
        width: renderW,
        height: renderH
    };
}

export function backendToScreen(normalizedX, normalizedY) {
    if (!videoElement || !videoElement.videoWidth) return { x: 0, y: 0 };

    const videoW = videoElement.videoWidth;
    const videoH = videoElement.videoHeight;
    const displayRect = getVideoDisplayRect();

    const scale = displayRect.width / videoW;

    const vx = normalizedX * videoW;
    const vy = normalizedY * videoH;
    const screenX = displayRect.left + vx * scale;
    const screenY = displayRect.top + vy * scale;

    return { x: screenX, y: screenY };
}
