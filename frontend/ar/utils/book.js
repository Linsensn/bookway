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
let searchTarget = '';
export let trackedBook = null;

export const BOOK_TRACKING = {
    maxNormalizedJump: 0.18,
    centerWeight: 0.55,
    confidenceWeight: 0.35,
    areaWeight: 0.1,
    boxSmoothAlpha: 0.32,
    maxBoxMatchDistance: 0.16
};

export function setSearchTarget(title) {
    searchTarget = String(title || '').trim().toLowerCase().replace(/\s+/g, '');
    trackedBook = null;
}

function normalizeText(value) {
    return String(value || '').trim().toLowerCase().replace(/\s+/g, '');
}

function matchesTarget(book) {
    if (!searchTarget) return false;
    return normalizeText(`${book.title || ''}${book.author || ''}`).includes(searchTarget);
}

function getBookArea(book) {
    return (book.normalized_w || 0) * (book.normalized_h || 0);
}

function getYoloConfidence(book) {
    return book?.yolo_confidence ?? book?.confidence ?? 0;
}

function getOcrConfidence(book) {
    return book?.ocr_confidence ?? book?.confidence ?? 0;
}

function getNormalizedDistance(a, b) {
    return Math.hypot(a.normalized_x - b.normalized_x, a.normalized_y - b.normalized_y);
}

function smoothValue(previous, next, alpha) {
    return previous + (next - previous) * alpha;
}

function smoothBookBox(previous, next) {
    const alpha = BOOK_TRACKING.boxSmoothAlpha;
    return {
        ...next,
        normalized_x: smoothValue(previous.normalized_x, next.normalized_x, alpha),
        normalized_y: smoothValue(previous.normalized_y, next.normalized_y, alpha),
        normalized_w: smoothValue(previous.normalized_w, next.normalized_w, alpha),
        normalized_h: smoothValue(previous.normalized_h, next.normalized_h, alpha)
    };
}

function findNearestPrevious(book, candidates, usedIndexes) {
    return candidates
        .map((candidate, index) => ({
            candidate,
            index,
            distance: getNormalizedDistance(book, candidate)
        }))
        .filter(item => !usedIndexes.has(item.index) && item.distance <= BOOK_TRACKING.maxBoxMatchDistance)
        .sort((a, b) => a.distance - b.distance)[0] || null;
}

function smoothBookList(list) {
    if (!lastBookList.length) return [...list];

    const usedIndexes = new Set();
    return list.map(book => {
        const matched = findNearestPrevious(book, lastBookList, usedIndexes);
        if (!matched) return book;

        usedIndexes.add(matched.index);
        return smoothBookBox(matched.candidate, book);
    });
}

function scoreInitialBook(book) {
    const centerDistance = Math.hypot(book.normalized_x - 0.5, book.normalized_y - 0.5);
    const centerScore = Math.max(0, 1 - centerDistance / Math.SQRT1_2);
    const confidence = getYoloConfidence(book);
    const areaScore = Math.min(1, getBookArea(book) / 0.2);
    return centerScore * BOOK_TRACKING.centerWeight
        + confidence * BOOK_TRACKING.confidenceWeight
        + areaScore * BOOK_TRACKING.areaWeight;
}

function selectTrackedBook(list) {
    if (!list?.length) return null;

    const matched = list.filter(matchesTarget);
    if (matched.length) {
        trackedBook = matched
            .map(book => ({
                book,
                distance: Math.hypot(book.normalized_x - 0.5, book.normalized_y - 0.5)
            }))
            .sort((a, b) => a.distance - b.distance)[0].book;
        return trackedBook;
    }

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
    const tl = backendToScreen(book.normalized_x - book.normalized_w / 2, book.normalized_y - book.normalized_h / 2);
    const br = backendToScreen(book.normalized_x + book.normalized_w / 2, book.normalized_y + book.normalized_h / 2);
    const displayRect = getVideoDisplayRect();
    const left = Math.max(displayRect.left, Math.min(tl.x, displayRect.left + displayRect.width));
    const top = Math.max(displayRect.top, Math.min(tl.y, displayRect.top + displayRect.height));
    const right = Math.max(displayRect.left, Math.min(br.x, displayRect.left + displayRect.width));
    const bottom = Math.max(displayRect.top, Math.min(br.y, displayRect.top + displayRect.height));
    const isMatch = matchesTarget(book);

    const box = document.createElement('div');
    box.className = `book-box${isMatch ? ' is-target' : ''}`;
    box.style.left = `${left}px`;
    box.style.top = `${top}px`;
    box.style.width = `${Math.max(2, right - left)}px`;
    box.style.height = `${Math.max(2, bottom - top)}px`;

    const label = document.createElement('div');
    label.className = 'book-box__label';
    const title = book.title || '识别中';
    const shortTitle = title.length > 10 ? `${title.slice(0, 8)}..` : title;
    label.textContent = `${shortTitle} ${Math.round(getOcrConfidence(book) * 100)}%`;
    box.appendChild(label);

    return box;
}

function clearBookBoxesOnly() {
    document.querySelectorAll('.book-box').forEach(box => box.remove());
}

export function drawBookList(list) {
    clearBookBoxesOnly();
    if (!list?.length) {
        clearAllBookBoxes(true);
        return;
    }

    const renderedList = smoothBookList(list);
    lastBookList = renderedList.map(book => ({ ...book }));
    renderedList.forEach(book => document.body.appendChild(drawBookBox(book)));
    const target = selectTrackedBook(renderedList);
    if (target) {
        const p = backendToScreen(target.normalized_x, target.normalized_y);
        updateArrow(p.x, p.y);
    }
}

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
