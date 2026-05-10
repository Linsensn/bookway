/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\api.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:17:52
 * @Desc    : YOLO 识别接口轮询
 */

import { getDeviceId, captureImage } from './camera.js'
import { drawBookList } from './book.js'
import { stopArrowAnimation } from './arrow.js'

export const API_CONFIG = { url: "http://localhost:8000/api/v1/cv/recognize", interval: 1200 };
let pollingInterval = null;
const deviceId = getDeviceId();

export async function fetchData() {
    const status = document.getElementById('status');
    const debug = document.getElementById('debug');
    const video = document.getElementById('camera-video');
    if (video.readyState < 2) { debug.innerText = "等待摄像头"; return; }
    try {
        const blob = await captureImage(video);
        const fd = new FormData();
        fd.append('image', blob);
        fd.append('client_timestamp', Date.now());
        const res = await fetch(API_CONFIG.url, { method: 'POST', headers: { 'X-Device-ID': deviceId }, body: fd });
        const data = await res.json();
        if (data.code === 200 && data.data?.result) {
            drawBookList(data.data.result);
            status.innerHTML = `✅共${data.data.result.length}本`;
            debug.innerHTML = `${data.data.result[0]?.title?.slice(0,12)} ${Math.round(data.data.result[0]?.confidence*100)}%`;
        } else {
            drawBookList([]);
            status.innerHTML = "扫描";
            debug.innerHTML = data.message || "未检测书籍";
        }
    } catch (e) {
        console.error(e);
        debug.innerText = "网络异常";
    }
}

export function startApiPolling() {
    clearInterval(pollingInterval);
    fetchData();
    pollingInterval = setInterval(fetchData, API_CONFIG.interval);
}

export function stopApiPolling() {
    clearInterval(pollingInterval);
    stopArrowAnimation();
}