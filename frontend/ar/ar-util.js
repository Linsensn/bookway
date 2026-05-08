/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar-util.js
 * @Author  : 孔令哲
 * @Date    : 2026-04-20 21:20:52
 * @Desc    : AR 识别页工具模块。负责摄像头画面坐标映射、书脊检测框绘制、
 *            AR 屏幕箭头 DOM 渲染、箭头低通滤波工具，
 *            以及周期性调用后端 YOLO 识别接口获取书脊归一化坐标。
 */

let arrowHead = null;
let arrowShaft = null;
let pollingInterval = null;
let deviceId = null;
let lastBookList = [];
let videoElement = null;
let arrowAnimationId = null;
let lastDetectionAt = 0;
let trackedBook = null;

const arrowPose = {
    targetX: 0,
    targetY: 0,
    renderX: 0,
    renderY: 0,
    hasTarget: false,
    hasRender: false,
};

const ARROW_SMOOTHING = {
    // 指数低通滤波系数：越小越稳，越大越跟手。
    followAlpha: 0.22,
    // 目标跳变较大时提高跟随速度，避免箭头拖影过长。
    snapAlpha: 0.65,
    snapDistance: 220,
    // 后端偶发未识别时保留箭头一小段时间，减少闪烁。
    lostTargetGraceMs: 1800,
};

const BOOK_TRACKING = {
    // 归一化坐标系下允许继续认为是同一本候选书脊的最大跳变距离。
    maxNormalizedJump: 0.18,
    // 未锁定候选时，优先选择画面中心附近、置信度高、面积较大的书脊。
    centerWeight: 0.55,
    confidenceWeight: 0.35,
    areaWeight: 0.1,
};

const BACKEND_SIZE = 640;

export const API_CONFIG = {
    url: "http://localhost:8000/api/v1/cv/recognize",
    interval: 1200,
};

function getLowPassAlpha(distance, config = ARROW_SMOOTHING) {
    return distance > config.snapDistance ? config.snapAlpha : config.followAlpha;
}

function lowPassValue(current, target, alpha) {
    return current + (target - current) * alpha;
}

function smoothPoint(current, target, config = ARROW_SMOOTHING) {
    const dx = target.x - current.x;
    const dy = target.y - current.y;
    const alpha = getLowPassAlpha(Math.hypot(dx, dy), config);

    return {
        x: lowPassValue(current.x, target.x, alpha),
        y: lowPassValue(current.y, target.y, alpha),
    };
}

function resetArrowPose() {
    arrowPose.targetX = 0;
    arrowPose.targetY = 0;
    arrowPose.renderX = 0;
    arrowPose.renderY = 0;
    arrowPose.hasTarget = false;
    arrowPose.hasRender = false;
    trackedBook = null;
}

function setArrowDisplay(display) {
    if (!arrowHead || !arrowShaft) return;
    arrowHead.style.display = display;
    arrowShaft.style.display = display;
}

function renderArrowAt(x, y) {
    if (!arrowHead || !arrowShaft) return;

    arrowHead.style.left = x + 'px';
    arrowHead.style.top = y + 'px';

    arrowShaft.style.left = x + 'px';
    arrowShaft.style.top = y + 'px';
}

function startArrowAnimation() {
    if (arrowAnimationId) return;

    const tick = () => {
        if (arrowPose.hasTarget) {
            if (!arrowPose.hasRender) {
                arrowPose.renderX = arrowPose.targetX;
                arrowPose.renderY = arrowPose.targetY;
                arrowPose.hasRender = true;
            } else {
                const smoothed = smoothPoint(
                    { x: arrowPose.renderX, y: arrowPose.renderY },
                    { x: arrowPose.targetX, y: arrowPose.targetY }
                );
                arrowPose.renderX = smoothed.x;
                arrowPose.renderY = smoothed.y;
            }

            renderArrowAt(arrowPose.renderX, arrowPose.renderY);
        }

        arrowAnimationId = requestAnimationFrame(tick);
    };

    arrowAnimationId = requestAnimationFrame(tick);
}

function getDeviceId() {
    let id = localStorage.getItem('bookway_device_id');
    if (!id) {
        id = 'bookway_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('bookway_device_id', id);
    }
    return id;
}

// 全屏精准坐标算法
function backendToScreen(normalizedX, normalizedY) {
    if (!videoElement || !videoElement.videoWidth) return { x: 0, y: 0 };

    const videoW = videoElement.videoWidth;
    const videoH = videoElement.videoHeight;
    const rect = videoElement.getBoundingClientRect();

    // 后端 640 正方形裁剪区域
    const cropSize = Math.min(videoW, videoH);
    const cropX = (videoW - cropSize) / 2;
    const cropY = (videoH - cropSize) / 2;

    // cover 模式专用缩放
    const scale = Math.max(rect.width / videoW, rect.height / videoH);
    const renderW = videoW * scale;
    const renderH = videoH * scale;

    // cover 模式自动居中偏移补偿
    const offsetX = (rect.width - renderW) / 2;
    const offsetY = (rect.height - renderH) / 2;

    // 真实屏幕坐标
    const vx = cropX + normalizedX * cropSize;
    const vy = cropY + normalizedY * cropSize;
    const screenX = rect.left + offsetX + vx * scale;
    const screenY = rect.top + offsetY + vy * scale;

    return { x: screenX, y: screenY };
}

// 窗口变化清空重绘
function setupResizeListener() {
    let timer;
    window.addEventListener('resize', () => {
        clearTimeout(timer);
        timer = setTimeout(() => {
            if (lastBookList.length) drawBookList(lastBookList);
        }, 100);
    });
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
        will-change: left, top;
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
        will-change: left, top;
        display: none;
    `;
    document.body.appendChild(arrowShaft);

    resetArrowPose();
    startArrowAnimation();

    console.log(" AR 全屏精准系统已启动");
    return true;
}

export function updateArrow(x, y, isNormalized = false) {
    if (!arrowHead || !arrowShaft) return;
    startArrowAnimation();

    let sx, sy;
    if (isNormalized) {
        const pos = backendToScreen(x, y);
        sx = pos.x;
        sy = pos.y;
    } else {
        sx = x;
        sy = y;
    }

    arrowPose.targetX = sx;
    arrowPose.targetY = sy;
    arrowPose.hasTarget = true;
    lastDetectionAt = Date.now();
    setArrowDisplay('block');
}

export function hideArrow() {
    setArrowDisplay('none');
    resetArrowPose();
}

function hideArrowIfTargetLost() {
    if (!arrowPose.hasTarget) return;

    if (Date.now() - lastDetectionAt > ARROW_SMOOTHING.lostTargetGraceMs) {
        hideArrow();
    }
}

function getBookArea(book) {
    return (book.normalized_w || 0) * (book.normalized_h || 0);
}

function getNormalizedDistance(a, b) {
    return Math.hypot(a.normalized_x - b.normalized_x, a.normalized_y - b.normalized_y);
}

function scoreInitialBook(book) {
    const centerDistance = Math.hypot(book.normalized_x - 0.5, book.normalized_y - 0.5);
    const centerScore = Math.max(0, 1 - centerDistance / Math.SQRT1_2);
    const confidence = book.confidence || 0;
    const areaScore = Math.min(1, getBookArea(book) / 0.2);

    return centerScore * BOOK_TRACKING.centerWeight
        + confidence * BOOK_TRACKING.confidenceWeight
        + areaScore * BOOK_TRACKING.areaWeight;
}

function selectTrackedBook(list) {
    if (!list?.length) return null;

    if (trackedBook) {
        const nearest = list
            .map(book => ({ book, distance: getNormalizedDistance(book, trackedBook) }))
            .sort((a, b) => a.distance - b.distance)[0];

        if (nearest && nearest.distance <= BOOK_TRACKING.maxNormalizedJump) {
            trackedBook = nearest.book;
            return trackedBook;
        }
    }

    trackedBook = list
        .map(book => ({ book, score: scoreInitialBook(book) }))
        .sort((a, b) => b.score - a.score)[0]?.book || null;

    return trackedBook;
}

function drawBookBox(book) {
    const tl = backendToScreen(
        book.normalized_x - book.normalized_w / 2,
        book.normalized_y - book.normalized_h / 2
    );
    const br = backendToScreen(
        book.normalized_x + book.normalized_w / 2,
        book.normalized_y + book.normalized_h / 2
    );

    const box = document.createElement('div');
    box.className = 'book-box';
    box.style.cssText = `
        position: fixed;
        left: ${tl.x}px;
        top: ${tl.y}px;
        width: ${br.x - tl.x}px;
        height: ${br.y - tl.y}px;
        border: 3px solid #00ff00;
        border-radius: 4px;
        z-index: 9997;
        pointer-events: none;
        box-shadow: 0 0 10px rgba(0,255,0,0.3);
    `;

    const label = document.createElement('div');
    label.style.cssText = `
        position: absolute;
        bottom: -22px;
        left: 0;
        background: rgba(0,0,0,0.7);
        color: #00ff00;
        padding: 2px 6px;
        border-radius: 3px;
        font-size: 10px;
        white-space: nowrap;
    `;
    const t = book.title || '?';
    label.textContent = `${t.length>10?t.slice(0,8)+'..':t} ${Math.round(book.confidence*100)}%`;
    box.appendChild(label);
    return box;
}

function clearBookBoxesOnly() {
    document.querySelectorAll('.book-box').forEach(b => b.remove());
}

// 先清空再重绘
export function clearAllBookBoxes({ keepArrow = false } = {}) {
    clearBookBoxesOnly();
    lastBookList = [];
    if (keepArrow) {
        hideArrowIfTargetLost();
    } else {
        hideArrow();
    }
}

export function drawBookList(list) {
    clearBookBoxesOnly();
    if (!list?.length) {
        clearAllBookBoxes({ keepArrow: true });
        return;
    }

    lastBookList = [...list];
    list.forEach(book => document.body.appendChild(drawBookBox(book)));

    const targetBook = selectTrackedBook(list);
    if (!targetBook) return;

    const pos = backendToScreen(targetBook.normalized_x, targetBook.normalized_y);
    updateArrow(pos.x, pos.y);
}

async function captureImage(video) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');

  const w = video.videoWidth;
  const h = video.videoHeight;
  const size = Math.min(w, h);
  const sx = (w - size) / 2;
  const sy = (h - size) / 2;

  // 固定输出 1280
  canvas.width = 1280;
  canvas.height = 1280;

  ctx.drawImage(video, sx, sy, size, size, 0, 0, 1280, 1280);

  // 压缩到 ≤150KB
  let quality = 0.85;
  let blob;
  do {
    blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', quality));
    quality -= 0.1;
  } while (blob.size > 150 * 1024 && quality > 0.3);

  return blob;
}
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

        const res = await fetch(API_CONFIG.url, {
            method: 'POST',
            headers: { 'X-Device-ID': deviceId },
            body: fd
        });
        const data = await res.json();

        if (data.code === 200 && data.data?.result) {
            drawBookList(data.data.result);
            status.innerHTML = `✅共${data.data.result.length}本`;
            debug.innerHTML = `${data.data.result[0].title?.slice(0,12)} ${Math.round(data.data.result[0].confidence*100)}%`;
        } else {
            clearAllBookBoxes({ keepArrow: true });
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
    if (arrowAnimationId) {
        cancelAnimationFrame(arrowAnimationId);
        arrowAnimationId = null;
    }
} 
