/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\arrow.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:18:22
 * @Desc    : 箭头渲染与平滑
 */

import { setVideoElement } from './coordinate.js'
import { backendToScreen } from './coordinate.js'
import { resetTrackedBook } from './book.js'

let arrowHead = null;
let arrowShaft = null;
let arrowAnimationId = null;
let lastDetectionAt = 0;
let lostTargetCheckInterval = null;

const arrowPose = {
    targetX: 0, targetY: 0, renderX: 0, renderY: 0, hasTarget: false, hasRender: false
};

export const ARROW_SMOOTHING = {
    followAlpha: 0.22, snapAlpha: 0.65, snapDistance: 220, lostTargetGraceMs: 1800
};

function getLowPassAlpha(distance) {
    return distance > ARROW_SMOOTHING.snapDistance ? ARROW_SMOOTHING.snapAlpha : ARROW_SMOOTHING.followAlpha;
}

function lowPassValue(current, target, alpha) {
    return current + (target - current) * alpha;
}

function smoothPoint(current, target) {
    const dx = target.x - current.x;
    const dy = target.y - current.y;
    const alpha = getLowPassAlpha(Math.hypot(dx, dy));
    return { x: lowPassValue(current.x, target.x, alpha), y: lowPassValue(current.y, target.y, alpha) };
}

function resetArrowPose() {
    arrowPose.targetX = 0; 
    arrowPose.targetY = 0; 
    arrowPose.renderX = 0; 
    arrowPose.renderY = 0;
    arrowPose.hasTarget = false; 
    arrowPose.hasRender = false;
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
                const smoothed = smoothPoint({ x: arrowPose.renderX, y: arrowPose.renderY }, { x: arrowPose.targetX, y: arrowPose.targetY });
                arrowPose.renderX = smoothed.x;
                arrowPose.renderY = smoothed.y;
            }
            renderArrowAt(arrowPose.renderX, arrowPose.renderY);
        }
        arrowAnimationId = requestAnimationFrame(tick);
    };
    arrowAnimationId = requestAnimationFrame(tick);
}

function startLostTargetCheck() {
    if (lostTargetCheckInterval) return;
    lostTargetCheckInterval = setInterval(() => {
        if (arrowPose.hasTarget && (Date.now() - lastDetectionAt) > ARROW_SMOOTHING.lostTargetGraceMs) {
            hideArrow();
        }
    }, 500);
}

function stopLostTargetCheck() {
    if (lostTargetCheckInterval) {
        clearInterval(lostTargetCheckInterval);
        lostTargetCheckInterval = null;
    }
}

export function initArrow(video) {
    setVideoElement(video);
    if (arrowHead) arrowHead.remove();
    if (arrowShaft) arrowShaft.remove();

    arrowHead = document.createElement('div');
    arrowHead.id = 'book-arrow';
    arrowHead.style.cssText = `
        position: fixed; left: -100px; top: -100px; width:0; height:0;
        border-left:18px solid transparent; border-right:18px solid transparent; border-bottom:40px solid #ff3366;
        transform:translate(-50%,-50%); z-index:1200; pointer-events:none;
        filter:drop-shadow(0 0 8px #ff3366); will-change:left,top; display:none;
    `;
    document.body.appendChild(arrowHead);

    arrowShaft = document.createElement('div');
    arrowShaft.id = 'arrow-shaft';
    arrowShaft.style.cssText = `
        position:fixed; left:-100px; top:-100px; width:5px; height:35px; background:#ff3366;
        transform:translate(-50%,15px); z-index:1199; pointer-events:none; border-radius:2px;
        will-change:left,top; display:none;
    `;
    document.body.appendChild(arrowShaft);

    resetArrowPose();
    startArrowAnimation();
    startLostTargetCheck();
}

export function updateArrow(x, y, isNormalized = false) {
    if (!arrowHead || !arrowShaft) return;
    startArrowAnimation();
    let sx = x, sy = y;
    if (isNormalized) {
        const p = backendToScreen(x, y); 
        sx = p.x; 
        sy = p.y;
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

export function stopArrowAnimation() {
    if (arrowAnimationId) { 
        cancelAnimationFrame(arrowAnimationId); 
        arrowAnimationId = null;
    }
    stopLostTargetCheck();
    hideArrow();
}

// 导出供外部获取最后检测时间（可选）
export function getLastDetectionAt() {
    return lastDetectionAt;
}

export { clearAllBookBoxes } from './book.js'
