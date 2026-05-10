/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar.js
 * @Author  ：孔令哲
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
        setTimeout(() => statusDiv.innerHTML = '就绪', 1500);
    };

    document.getElementById('randomBtn').onclick = () => {
        const x = Math.random() * window.innerWidth;
        const y = Math.random() * window.innerHeight;
        updateArrow(x, y);
        debugDiv.innerHTML = `随机 ${Math.round(x)},${Math.round(y)}`;
        statusDiv.innerHTML = '随机';
        setTimeout(() => statusDiv.innerHTML = '就绪', 1500);
    };

    document.getElementById('clearBtn').onclick = () => {
        clearAllBookBoxes();
        debugDiv.innerHTML = '已清除';
        statusDiv.innerHTML = '清除';
        setTimeout(() => statusDiv.innerHTML = '就绪', 1500);
    };

    document.getElementById('manualBtn').onclick = () => {
        const x = parseFloat(document.getElementById('manualX').value);
        const y = parseFloat(document.getElementById('manualY').value);
        if (!isNaN(x) && !isNaN(y)) {
            updateArrow(x, y);
            debugDiv.innerHTML = `手动 ${x},${y}`;
            statusDiv.innerHTML = '手动';
            setTimeout(() => statusDiv.innerHTML = '就绪', 1500);
        }
    };
}

async function init() {
    await lockPortrait();
    checkOrientation();
    window.addEventListener('resize', checkOrientation);
    window.addEventListener('orientationchange', checkOrientation);

    initArrow(video);
    bindTestButtons();

    const cameraReady = await startCamera();
    if (cameraReady) {
        setTimeout(() => {
            startApiPolling();
            statusDiv.innerHTML = '识别中';
        }, 1000);
    }
}

window.addEventListener('beforeunload', () => {
    stopApiPolling();
    if (currentStream) currentStream.getTracks().forEach(t => t.stop());
});

init();