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

export const API_CONFIG = { url: "/api/v1/cv/recognize", interval: 1200 };

let pollingTimeout = null;
let isRequesting = false;
let pollingActive = false;
let requestSequence = 0;  // 请求序列号
let lastProcessedSequence = 0;  // 最后处理的序列号
const deviceId = getDeviceId();

function scheduleNextFetch() {
    if (!pollingActive) return;
    pollingTimeout = setTimeout(() => {
        fetchData();
    }, API_CONFIG.interval);
}

export async function fetchData() {
    const status = document.getElementById('status');
    const debug = document.getElementById('debug');
    const video = document.getElementById('camera-video');
    
    if (video.readyState < 2) { 
        debug.innerText = "等待摄像头"; 
        scheduleNextFetch();
        return;
    }
    
    // 防止并发请求
    if (isRequesting) {
        debug.innerText = "请求中，跳过";
        return;
    }
    
    // 生成当前请求序列号
    const currentSeq = ++requestSequence;
    
    try {
        isRequesting = true;
        
        const blob = await captureImage(video);
        const fd = new FormData();
        fd.append('image', blob);
        fd.append('client_timestamp', Date.now());
        
        const res = await fetch(API_CONFIG.url, { 
            method: 'POST', 
            headers: { 'X-Device-ID': deviceId }, 
            body: fd 
        });
        
        const data = await res.json();
        
        // 检查：只有最新的请求结果才处理
        if (currentSeq < lastProcessedSequence) {
            console.log(`丢弃旧结果: seq=${currentSeq}, 已处理=${lastProcessedSequence}`);
            return;
        }
        
        // 更新已处理序列号
        lastProcessedSequence = currentSeq;
        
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
        status.innerHTML = "连接失败";
        drawBookList([]);  // 清空书籍显示
    } finally {
        isRequesting = false;
        
        // 递归调度下次请求（等待响应完成后再发起）
        scheduleNextFetch();
    }
}

export function startApiPolling() {
    stopApiPolling();
    // 重置序列号
    requestSequence = 0;
    lastProcessedSequence = 0;
    isRequesting = false;
    pollingActive = true;
    // 启动轮询链
    fetchData();
}

export function stopApiPolling() {
    pollingActive = false;
    if (pollingTimeout) {
        clearTimeout(pollingTimeout);
        pollingTimeout = null;
    }
    isRequesting = false;
    stopArrowAnimation();
}
