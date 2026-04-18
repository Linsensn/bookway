/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar-util.js
 * @Author : 孔令哲
 * @Desc : 2D高亮大箭头·带箭柄·彻底隐藏废弃3D场景
 */

// 全局变量
let arrowEntity = null;
let isSceneReady = false;

// API配置
export const API_CONFIG = {
    url: "https://m1.apifoxmock.com/m1/7939774-7698375-default/cv/recognize",
    interval: 1000,
};

// 兼容原有 3D 函数，全部空实现
export function createArrowModel() {
    return document.createElement('a-entity');
}

export function initArrow() {
    // 直接彻底隐藏整个A-Frame 3D场景，永远不会出现多余三角
    const aScene = document.querySelector('a-scene');
    if(aScene) aScene.style.display = 'none';

    isSceneReady = true;
    console.log("2D 高亮箭头已启动，已永久关闭废弃3D场景");
    return true;
}

export function screenTo3D() {
    return { x: 0, y: 0, z: 0 };
}

// ===========================
// 大箭头 + 长箭柄 + 超亮霓虹发光
// ===========================
export function updateArrow(x, y, isNormalized = false) {
    try {
        const old = document.getElementById('book-arrow');
        if (old) old.remove();
        const oldStick = document.getElementById('book-arrow-stick');
        if (oldStick) oldStick.remove();

        let finalX, finalY;
        if (isNormalized) {
            finalX = x * window.innerWidth;
            finalY = y * window.innerHeight;
        } else {
            finalX = x;
            finalY = y;
        }

        // 箭头头部
        const arrow = document.createElement('div');
        arrow.id = 'book-arrow';
        arrow.style.cssText = `
            position: fixed;
            left: ${finalX}px;
            top: ${finalY}px;
            width: 0;
            height: 0;
            border-left: 22px solid transparent;
            border-right: 22px solid transparent;
            border-bottom: 45px solid #ff2255;
            transform: translate(-50%, calc(-50% - 10px));
            z-index: 9999;
            pointer-events: none;
            filter: drop-shadow(0 0 12px #ff2255) drop-shadow(0 0 25px #ff5588);
        `;

        // 箭柄
        const stick = document.createElement('div');
        stick.id = 'book-arrow-stick';
        stick.style.cssText = `
            position: fixed;
            left: ${finalX}px;
            top: ${finalY}px;
            width: 8px;
            height: 35px;
            background: #ff2255;
            border-radius: 4px;
            transform: translate(-50%, 0);
            z-index: 9998;
            pointer-events: none;
            filter: drop-shadow(0 0 10px #ff2255);
        `;

        document.body.appendChild(stick);
        document.body.appendChild(arrow);
        return true;
    } catch (e) {
        console.error("箭头错误:", e);
        return false;
    }
}

// 清除所有界面元素
function clearAllBookBoxes() {
    document.querySelectorAll('#book-box, #book-arrow, #book-arrow-stick').forEach(el => el.remove());
}

// =========================== 完整长方形书框 ===========================
function drawSingleBookBox(book) {
    const w = window.innerWidth;
    const h = window.innerHeight;

    const cx = book.normalized_x * w;
    const cy = book.normalized_y * h;
    const bw = book.normalized_w * w;
    const bh = book.normalized_h * h;

    const left = cx - bw / 2;
    const top = cy - bh / 2;

    const box = document.createElement('div');
    box.id = 'book-box';
    box.style.cssText = `
        position: fixed;
        left: ${left}px;
        top: ${top}px;
        width: ${bw}px;
        height: ${bh}px;
        border: 3px solid #ff3366;
        border-radius: 6px;
        z-index: 999;
        pointer-events: none;
        box-shadow: 0 0 8px #ff3366;
    `;
    document.body.appendChild(box);
}

// 批量绘制所有书架图书
export function drawBookList(bookList) {
    clearAllBookBoxes();
    if (!bookList.length) return;

    bookList.forEach(book => drawSingleBookBox(book));

    const first = bookList[0];
    updateArrow(first.normalized_x, first.normalized_y, true);
}

// 请求后端接口
export async function fetchData() {
    const statusDiv = document.getElementById('status');
    const debug = document.getElementById("debug");

    try {
        const res = await fetch(API_CONFIG.url, {
            method: "POST",
            headers: { "X-Device-ID": "bookway-test" }
        });
        const data = await res.json();

        if (data.code === 200 && data.success && data.data?.result) {
            drawBookList(data.data.result);
            statusDiv.innerText = `识别到 ${data.data.result.length} 本书`;
            debug.innerText = "已对准目标书籍";
        }
    } catch (e) {
        debug.innerText = "接口连接中...";
    }
}

export function startApiPolling() {
    fetchData();
    setInterval(fetchData, API_CONFIG.interval);
}

export function showScreenIndicator(x, y) {
    const el = document.getElementById('arrowIndicator');
    if (el) {
        el.style.left = x + 'px';
        el.style.top = y + 'px';
        el.style.display = 'block';
    }
}