/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar-util.js
 * @Author  : 孔令哲
 * @Date    : 2026-04-19 23:28:54
 * @Desc    : AR图书识别核心工具库 - 提供坐标转换、箭头渲染、书框绘制、API通信功能
 */

// 全局变量 
let arrowHead = null;
let arrowShaft = null;
let currentBookBoxes = [];
let pollingInterval = null;
let deviceId = null;
let lastBookList = [];
let videoElement = null;

export const API_CONFIG = {
    url: "http://localhost:8000/api/v1/cv/recognize",
    interval: 1200,
};

function getDeviceId() {
    let id = localStorage.getItem('bookway_device_id');
    if (!id) {
        id = 'bookway_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('bookway_device_id', id);
    }
    return id;
}

// 正确的坐标转换 
// 后端坐标是基于 640x640 图像的
function backendToScreen(normalizedX, normalizedY) {
    if (!videoElement || !videoElement.videoWidth) {
        // 降级：直接按屏幕比例
        return {
            x: normalizedX * window.innerWidth,
            y: normalizedY * window.innerHeight
        };
    }
    
    // 1. 后端坐标 → 后端图像像素坐标 
    const backendX = normalizedX * 640;
    const backendY = normalizedY * 640;
    
    // 2. 获取原始视频尺寸
    const videoWidth = videoElement.videoWidth;
    const videoHeight = videoElement.videoHeight;
    const cropSize = Math.min(videoWidth, videoHeight);
    
    // 3. 裁剪区域
    const cropX = (videoWidth - cropSize) / 2;
    const cropY = (videoHeight - cropSize) / 2;
    
    // 4. 后端坐标 → 原始视频坐标
    const videoX = cropX + (backendX / 640) * cropSize;
    const videoY = cropY + (backendY / 640) * cropSize;
    
    // 5. 获取视频在屏幕上的显示区域
    const videoRect = videoElement.getBoundingClientRect();
    
    // 6. 原始视频坐标 → 屏幕坐标
    const scaleX = videoRect.width / videoWidth;
    const scaleY = videoRect.height / videoHeight;
    const scale = Math.max(scaleX, scaleY);
    
    // 7. 计算屏幕坐标
    let screenX = videoRect.left + videoX * scale;
    let screenY = videoRect.top + videoY * scale;
    
    // 8. 边界限制
    screenX = Math.max(videoRect.left, Math.min(videoRect.right, screenX));
    screenY = Math.max(videoRect.top, Math.min(videoRect.bottom, screenY));
    
    return { x: screenX, y: screenY };
}

// 监听窗口大小变化
function setupResizeListener() {
    let resizeTimer = null;
    window.addEventListener('resize', () => {
        if (resizeTimer) clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => {
            console.log('窗口大小改变，重新绘制');
            if (lastBookList.length > 0) {
                redrawAllBoxes();
            }
        }, 150);
    });
}

// 重新绘制所有书框
function redrawAllBoxes() {
    if (!lastBookList || lastBookList.length === 0) return;
    
    const boxes = document.querySelectorAll('.book-box');
    boxes.forEach((box, index) => {
        if (index < lastBookList.length) {
            const book = lastBookList[index];
            
            // 计算四个角在屏幕上的位置
            const topLeft = backendToScreen(
                book.normalized_x - book.normalized_w / 2,
                book.normalized_y - book.normalized_h / 2
            );
            const bottomRight = backendToScreen(
                book.normalized_x + book.normalized_w / 2,
                book.normalized_y + book.normalized_h / 2
            );
            
            box.style.left = topLeft.x + 'px';
            box.style.top = topLeft.y + 'px';
            box.style.width = (bottomRight.x - topLeft.x) + 'px';
            box.style.height = (bottomRight.y - topLeft.y) + 'px';
            
            const label = box.querySelector('div');
            if (label) {
                const shortTitle = book.title ? (book.title.length > 10 ? book.title.slice(0, 8) + '..' : book.title) : '?';
                label.textContent = `${shortTitle} ${Math.round(book.confidence * 100)}%`;
            }
        }
    });
    
    if (lastBookList.length > 0) {
        const firstBook = lastBookList[0];
        const screenPos = backendToScreen(firstBook.normalized_x, firstBook.normalized_y);
        updateArrow(screenPos.x, screenPos.y, false);
    }
}

export function initArrow(video) {
    videoElement = video;
    deviceId = getDeviceId();
    setupResizeListener();
    
    if (arrowHead) arrowHead.remove();
    if (arrowShaft) arrowShaft.remove();
    
    arrowHead = document.createElement('div');
    arrowHead.id = 'book-arrow';
    arrowHead.style.cssText = `
        position: fixed;
        left: -100px;
        top: -100px;
        width: 0;
        height: 0;
        border-left: 18px solid transparent;
        border-right: 18px solid transparent;
        border-bottom: 40px solid #ff3366;
        transform: translate(-50%, -50%);
        z-index: 9999;
        pointer-events: none;
        filter: drop-shadow(0 0 8px #ff3366);
        display: none;
    `;
    document.body.appendChild(arrowHead);
    
    arrowShaft = document.createElement('div');
    arrowShaft.id = 'arrow-shaft';
    arrowShaft.style.cssText = `
        position: fixed;
        left: -100px;
        top: -100px;
        width: 5px;
        height: 35px;
        background: #ff3366;
        transform: translate(-50%, 15px);
        z-index: 9998;
        pointer-events: none;
        border-radius: 2px;
        display: none;
    `;
    document.body.appendChild(arrowShaft);
    
    console.log(" 箭头系统初始化完成");
    return true;
}

export function updateArrow(x, y, isNormalized = false) {
    if (!arrowHead || !arrowShaft) return;
    
    let screenX, screenY;
    if (isNormalized) {
        const pos = backendToScreen(x, y);
        screenX = pos.x;
        screenY = pos.y;
    } else {
        screenX = x;
        screenY = y;
    }
    
    screenX = Math.max(20, Math.min(window.innerWidth - 20, screenX));
    screenY = Math.max(40, Math.min(window.innerHeight - 40, screenY));
    
    arrowHead.style.left = screenX + 'px';
    arrowHead.style.top = screenY + 'px';
    arrowHead.style.display = 'block';
    
    arrowShaft.style.left = screenX + 'px';
    arrowShaft.style.top = screenY + 'px';
    arrowShaft.style.display = 'block';
}

export function hideArrow() {
    if (arrowHead) arrowHead.style.display = 'none';
    if (arrowShaft) arrowShaft.style.display = 'none';
}

// 绘制书框
function drawBookBox(book) {
    // 计算四个角在屏幕上的位置
    const topLeft = backendToScreen(
        book.normalized_x - book.normalized_w / 2,
        book.normalized_y - book.normalized_h / 2
    );
    const bottomRight = backendToScreen(
        book.normalized_x + book.normalized_w / 2,
        book.normalized_y + book.normalized_h / 2
    );
    
    const box = document.createElement('div');
    box.className = 'book-box';
    box.style.cssText = `
        position: fixed;
        left: ${topLeft.x}px;
        top: ${topLeft.y}px;
        width: ${bottomRight.x - topLeft.x}px;
        height: ${bottomRight.y - topLeft.y}px;
        border: 3px solid #00ff00;
        border-radius: 4px;
        z-index: 9997;
        pointer-events: none;
        box-shadow: 0 0 10px rgba(0, 255, 0, 0.3);
    `;
    
    const label = document.createElement('div');
    label.style.cssText = `
        position: absolute;
        bottom: -22px;
        left: 0;
        background: rgba(0, 0, 0, 0.7);
        color: #00ff00;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 10px;
        font-family: monospace;
        white-space: nowrap;
    `;
    const shortTitle = book.title ? (book.title.length > 10 ? book.title.slice(0, 8) + '..' : book.title) : '?';
    label.textContent = `${shortTitle} ${Math.round(book.confidence * 100)}%`;
    box.appendChild(label);
    
    return box;
}

export function clearAllBookBoxes() {
    const boxes = document.querySelectorAll('.book-box');
    boxes.forEach(box => box.remove());
    currentBookBoxes = [];
    lastBookList = [];
    hideArrow();
}

export function drawBookList(bookList) {
    clearAllBookBoxes();
    if (!bookList || bookList.length === 0) {
        lastBookList = [];
        return;
    }
    
    lastBookList = JSON.parse(JSON.stringify(bookList));
    
    bookList.forEach(book => {
        const box = drawBookBox(book);
        document.body.appendChild(box);
        currentBookBoxes.push(box);
    });
    
    const firstBook = bookList[0];
    const screenPos = backendToScreen(firstBook.normalized_x, firstBook.normalized_y);
    updateArrow(screenPos.x, screenPos.y, false);
}

async function captureImage(video) {
    const canvas = document.createElement('canvas');
    canvas.width = 640;
    canvas.height = 640;
    const ctx = canvas.getContext('2d');
    
    const videoWidth = video.videoWidth;
    const videoHeight = video.videoHeight;
    const size = Math.min(videoWidth, videoHeight);
    const sx = (videoWidth - size) / 2;
    const sy = (videoHeight - size) / 2;
    
    ctx.drawImage(video, sx, sy, size, size, 0, 0, 640, 640);
    
    let quality = 0.75;
    let blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', quality));
    
    while (blob.size > 150 * 1024 && quality > 0.5) {
        quality -= 0.1;
        blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', quality));
    }
    
    return blob;
}

export async function fetchData() {
    const statusEl = document.getElementById('status');
    const debugEl = document.getElementById('debug');
    const video = document.getElementById('camera-video');
    
    if (!video || video.readyState < 2 || !video.videoWidth) {
        if (debugEl) debugEl.innerText = "等待摄像头";
        return;
    }
    
    try {
        const imageBlob = await captureImage(video);
        
        const formData = new FormData();
        formData.append('image', imageBlob, 'frame.jpg');
        formData.append('client_timestamp', Date.now().toString());
        
        const response = await fetch(API_CONFIG.url, {
            method: 'POST',
            headers: { 'X-Device-ID': deviceId },
            body: formData
        });
        
        const result = await response.json();
        
        if (result.code === 200 && result.success && result.data) {
            const books = result.data.result || [];
            
            if (books.length > 0) {
                drawBookList(books);
                if (statusEl) statusEl.innerHTML = `✅ 共${books.length}本`;
                if (debugEl) debugEl.innerHTML = `${books[0].title?.slice(0, 12) || '?'} ${Math.round(books[0].confidence * 100)}%`;
            } else {
                clearAllBookBoxes();
                if (statusEl) statusEl.innerHTML = " 扫描";
                if (debugEl) debugEl.innerHTML = "未检测到书籍";
            }
        } else if (result.code === 10002) {
            clearAllBookBoxes();
            if (statusEl) statusEl.innerHTML = " 靠近";
            if (debugEl) debugEl.innerHTML = "请靠近书脊";
        } else {
            clearAllBookBoxes();
            if (statusEl) statusEl.innerHTML = " 识别";
            if (debugEl) debugEl.innerHTML = result.message || "等待识别";
        }
        
    } catch (error) {
        console.error('请求失败:', error);
        const debugEl = document.getElementById('debug');
        if (debugEl) debugEl.innerHTML = "网络异常";
    }
}

export function startApiPolling() {
    if (pollingInterval) clearInterval(pollingInterval);
    fetchData();
    pollingInterval = setInterval(fetchData, API_CONFIG.interval);
}

export function stopApiPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}