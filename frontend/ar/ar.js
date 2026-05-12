/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:15:16
 * @Desc    : AR页面主逻辑入口
 */

import { initArrow, updateArrow, clearAllBookBoxes } from './utils/arrow.js'
import { startApiPolling, stopApiPolling } from './utils/api.js'

const video = document.getElementById('camera-video');
const statusDiv = document.getElementById('status');
const debugDiv = document.getElementById('debug');
const landscapeHint = document.getElementById('landscapeHint');

let currentStream = null;
let pollingActive = false;

async function lockPortrait() {
    try {
        if (screen.orientation && screen.orientation.lock) {
            await screen.orientation.lock("portrait");
            console.log("竖屏锁定成功");
        }
    } catch (e) {
        console.log("不支持锁屏，将使用提示模式");
    }
}

function checkOrientation() {
    const isLandscape = window.innerWidth > window.innerHeight;
    landscapeHint.style.display = isLandscape ? "flex" : "none";
}

function restoreStatus() {
    if (pollingActive) {
        statusDiv.innerHTML = '识别中';
    } else {
        statusDiv.innerHTML = '就绪';
    }
}

async function startCamera() {
    try {
        if (currentStream) {
            currentStream.getTracks().forEach(track => track.stop());
        }

        const constraints = {
            video: { facingMode: 'environment', width: 1920, height: 1080 }
        };

        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        currentStream = stream;
        video.srcObject = stream;

        await new Promise(resolve => {
            video.onloadedmetadata = () => {
                video.play();
                resolve();
            };
        });

        statusDiv.innerHTML = '就绪';
        debugDiv.innerHTML = '识别中';
        return true;
    } catch (error) {
        console.error('摄像头启动失败:', error);
        statusDiv.innerHTML = '无权限';
        debugDiv.innerHTML = '请允许摄像头权限';
        return false;
    }
}

function bindTestButtons() {
    document.getElementById('centerBtn').onclick = () => {
        const x = window.innerWidth / 2;
        const y = window.innerHeight / 2;
        updateArrow(x, y);
        debugDiv.innerHTML = `中心 ${Math.round(x)},${Math.round(y)}`;
        statusDiv.innerHTML = '中心';
        setTimeout(() => restoreStatus(), 1500);
    };

    document.getElementById('randomBtn').onclick = () => {
        const x = Math.random() * window.innerWidth;
        const y = Math.random() * window.innerHeight;
        updateArrow(x, y);
        debugDiv.innerHTML = `随机 ${Math.round(x)},${Math.round(y)}`;
        statusDiv.innerHTML = '随机';
        setTimeout(() => restoreStatus(), 1500);
    };

    document.getElementById('clearBtn').onclick = () => {
        clearAllBookBoxes();
        debugDiv.innerHTML = '已清除';
        statusDiv.innerHTML = '清除';
        setTimeout(() => restoreStatus(), 1500);
    };

    document.getElementById('manualBtn').onclick = () => {
        const x = parseFloat(document.getElementById('manualX').value);
        const y = parseFloat(document.getElementById('manualY').value);
        if (!isNaN(x) && !isNaN(y)) {
            updateArrow(x, y);
            debugDiv.innerHTML = `手动 ${x},${y}`;
            statusDiv.innerHTML = '手动';
            setTimeout(() => restoreStatus(), 1500);
        }
    };
}

async function init() {
    await lockPortrait();
    checkOrientation();
    window.addEventListener('resize', checkOrientation);
    window.addEventListener('orientationchange', checkOrientation);

    bindTestButtons();

    // 先启动摄像头，等待流就绪后再初始化箭头
    const cameraReady = await startCamera();
    if (cameraReady) {
        // 摄像头已就绪，video 元数据已加载完成
        initArrow(video);
        
        // 启动轮询
        pollingActive = true;
        startApiPolling();
        statusDiv.innerHTML = '识别中';
    }
}

window.addEventListener('beforeunload', () => {
    pollingActive = false;
    stopApiPolling();
    if (currentStream) currentStream.getTracks().forEach(t => t.stop());
});

init();