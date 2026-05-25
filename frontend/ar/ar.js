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
const arErrorModal = document.getElementById('arErrorModal');
const arErrorTitle = document.getElementById('arErrorTitle');
const arErrorMessage = document.getElementById('arErrorMessage');
const arErrorDetail = document.getElementById('arErrorDetail');

let currentStream = null;
let pollingActive = false;
let pendingStatusTimer = null;

function hideArError() {
    arErrorModal?.classList.remove('is-open');
}

function showArError(title, message, detail) {
    if (!arErrorModal) return;
    arErrorTitle.textContent = title;
    arErrorMessage.textContent = message;
    arErrorDetail.textContent = detail;
    arErrorModal.classList.add('is-open');
}

async function lockPortrait() {
    try {
        if (screen.orientation && screen.orientation.lock) {
            await screen.orientation.lock("landscape");
            console.log("横屏锁定成功");
        }
    } catch (e) {
        console.log("不支持锁屏，将使用提示模式");
    }
}

function checkOrientation() {
    const isPortrait = window.innerHeight > window.innerWidth;
    landscapeHint.style.display = isPortrait ? "flex" : "none";
}

// 恢复真实状态
function restoreStatus() {
    if (pendingStatusTimer) {
        clearTimeout(pendingStatusTimer);
        pendingStatusTimer = null;
    }
    if (pollingActive) {
        statusDiv.innerHTML = '识别中';
    } else {
        statusDiv.innerHTML = '就绪';
    }
}

// 临时显示状态，指定时间后恢复真实状态
function setTemporaryStatus(text, duration = 1500) {
    if (pendingStatusTimer) {
        clearTimeout(pendingStatusTimer);
    }
    statusDiv.innerHTML = text;
    pendingStatusTimer = setTimeout(() => restoreStatus(), duration);
}

async function startCamera() {
    try {
        if (currentStream) {
            currentStream.getTracks().forEach(track => track.stop());
        }

        const constraints = {
            video: {
                facingMode: { ideal: 'environment' },
                width: { ideal: 1920 },
                height: { ideal: 1080 },
                aspectRatio: { ideal: 16 / 9 }
            }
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
        showArError('摄像头启动失败', '无法打开摄像头，请允许浏览器摄像头权限。', error.message || '请检查系统权限或刷新页面后重试。');
        return false;
    }
}

function bindTestButtons() {
    document.getElementById('centerBtn').onclick = () => {
        const x = window.innerWidth / 2;
        const y = window.innerHeight / 2;
        updateArrow(x, y);
        debugDiv.innerHTML = `中心 ${Math.round(x)},${Math.round(y)}`;
        setTemporaryStatus('中心');
    };

    document.getElementById('randomBtn').onclick = () => {
        const x = Math.random() * window.innerWidth;
        const y = Math.random() * window.innerHeight;
        updateArrow(x, y);
        debugDiv.innerHTML = `随机 ${Math.round(x)},${Math.round(y)}`;
        setTemporaryStatus('随机');
    };

    document.getElementById('clearBtn').onclick = () => {
        clearAllBookBoxes();
        debugDiv.innerHTML = '已清除';
        setTemporaryStatus('清除');
    };

    document.getElementById('manualBtn').onclick = () => {
        const x = parseFloat(document.getElementById('manualX').value);
        const y = parseFloat(document.getElementById('manualY').value);
        if (!isNaN(x) && !isNaN(y)) {
            updateArrow(x, y);
            debugDiv.innerHTML = `手动 ${x},${y}`;
            setTemporaryStatus('手动');
        }
    };
}

async function init() {
    await lockPortrait();
    checkOrientation();
    window.addEventListener('resize', checkOrientation);
    window.addEventListener('orientationchange', checkOrientation);

    document.getElementById('arErrorClose')?.addEventListener('click', hideArError);
    document.getElementById('arErrorConfirm')?.addEventListener('click', hideArError);
    arErrorModal?.addEventListener('click', (event) => {
        if (event.target === arErrorModal) hideArError();
    });

    bindTestButtons();

    const cameraReady = await startCamera();
    if (cameraReady) {
        initArrow(video);
        
        // 启动轮询并标记状态
        pollingActive = true;
        startApiPolling();
        statusDiv.innerHTML = '识别中';
    }
}

window.addEventListener('beforeunload', () => {
    pollingActive = false;
    if (pendingStatusTimer) {
        clearTimeout(pendingStatusTimer);
    }
    stopApiPolling();
    if (currentStream) currentStream.getTracks().forEach(t => t.stop());
});

init();
