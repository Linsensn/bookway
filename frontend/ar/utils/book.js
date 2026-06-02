/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\book.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:18:49
 * @Desc    : 书框绘制与跟踪
 */

import { backendToScreen, getVideoDisplayRect } from './coordinate.js'
import { updateArrow, hideArrow } from './arrow.js'

let lastBookList = [];
export let trackedBook = null;

export const BOOK_TRACKING = {
    maxNormalizedJump: 0.18, 
    centerWeight: 0.55, 
    confidenceWeight: 0.35, 
    areaWeight: 0.1
};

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
    return centerScore * 0.55 + confidence * 0.35 + areaScore * 0.1;
}

function selectTrackedBook(list) {
    if (!list?.length) return null;
    if (trackedBook) {
        const nearest = list.map(b => ({ b, d: getNormalizedDistance(b, trackedBook) })).sort((a, b) => a.d - b.d)[0];
        if (nearest && nearest.d <= 0.18) { 
            trackedBook = nearest.b; 
            return trackedBook; 
        }
    }
    trackedBook = list.map(b => ({ b, s: scoreInitialBook(b) })).sort((a, b) => b.s - a.s)[0]?.b || null;
    return trackedBook;
}

function drawBookBox(book) {
    const tl = backendToScreen(book.normalized_x - book.normalized_w/2, book.normalized_y - book.normalized_h/2);
    const br = backendToScreen(book.normalized_x + book.normalized_w/2, book.normalized_y + book.normalized_h/2);
    const displayRect = getVideoDisplayRect();
    const left = Math.max(displayRect.left, Math.min(tl.x, displayRect.left + displayRect.width));
    const top = Math.max(displayRect.top, Math.min(tl.y, displayRect.top + displayRect.height));
    const right = Math.max(displayRect.left, Math.min(br.x, displayRect.left + displayRect.width));
    const bottom = Math.max(displayRect.top, Math.min(br.y, displayRect.top + displayRect.height));
    const box = document.createElement('div');
    box.className = 'book-box';
    box.style.cssText = `position:fixed; left:${left}px; top:${top}px; width:${Math.max(2, right-left)}px; height:${Math.max(2, bottom-top)}px; border:3px solid #0f0; border-radius:4px; z-index:9997; pointer-events:none; box-shadow:0 0 10px rgba(0,255,0,0.3);`;
    const label = document.createElement('div');
    label.style.cssText = 'position:absolute; bottom:-22px; left:0; background:rgba(0,0,0,0.7); color:#0f0; padding:2px 6px; border-radius:3px; font-size:10px; white-space:nowrap;';
    const t = book.title || '?';
    label.textContent = `${t.length>10?t.slice(0,8)+'..':t} ${Math.round(book.confidence*100)}%`;
    box.appendChild(label);
    return box;
}

function clearBookBoxesOnly() { 
    document.querySelectorAll('.book-box').forEach(b => b.remove()); 
}

export function drawBookList(list) {
    clearBookBoxesOnly();
    if (!list?.length) { 
        clearAllBookBoxes(true); 
        return; 
    }
    lastBookList = [...list];
    list.forEach(b => document.body.appendChild(drawBookBox(b)));
    const target = selectTrackedBook(list);
    if (target) { 
        const p = backendToScreen(target.normalized_x, target.normalized_y); 
        updateArrow(p.x, p.y);
    }
}

// 重置书籍锁定
export function resetTrackedBook() {
    trackedBook = null;
}

export function clearAllBookBoxes(keepArrow = false) {
    clearBookBoxesOnly();
    lastBookList = [];
    if (!keepArrow) {
        hideArrow();
        resetTrackedBook();
    }
}
