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
const boxElements = new Map();
export let trackedBook = null;

export const BOOK_TRACKING = {
    maxNormalizedJump: 0.18,
    centerWeight: 0.55,
    confidenceWeight: 0.35,
    areaWeight: 0.1,
    steadySmoothAlpha: 0.28,
    followSmoothAlpha: 0.72,
    catchUpSmoothAlpha: 0.96,
    steadyDistance: 0.004,
    catchUpDistance: 0.035,
    maxBoxMatchDistance: 0.04
};

export function setSearchTarget(title) {
    searchTarget = String(title || '').trim().toLowerCase().replace(/\s+/g, '');
    trackedBook = null;
}

function normalizeText(value) {
    return String(value || '').trim().toLowerCase().replace(/\s+/g, '');
}

function matchesTarget(book) {
    return book?.is_target === true;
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
    const centerDistance = getNormalizedDistance(previous, next);
    const sizeDistance = Math.max(
        Math.abs(previous.normalized_w - next.normalized_w),
        Math.abs(previous.normalized_h - next.normalized_h)
    );
    const movement = Math.max(centerDistance, sizeDistance);
    const alpha = movement <= BOOK_TRACKING.steadyDistance
        ? BOOK_TRACKING.steadySmoothAlpha
        : movement >= BOOK_TRACKING.catchUpDistance
            ? BOOK_TRACKING.catchUpSmoothAlpha
            : BOOK_TRACKING.followSmoothAlpha;
    return {
        ...next,
        render_key: previous.render_key || previous.book_id || next.book_id,
        normalized_x: smoothValue(previous.normalized_x, next.normalized_x, alpha),
        normalized_y: smoothValue(previous.normalized_y, next.normalized_y, alpha),
        normalized_w: smoothValue(previous.normalized_w, next.normalized_w, alpha),
        normalized_h: smoothValue(previous.normalized_h, next.normalized_h, alpha)
    };
}

function findNearestPrevious(book, candidates, usedIndexes) {
    const stableIdIndex = candidates.findIndex((candidate, index) => (
        !usedIndexes.has(index)
        && book.book_id
        && candidate.book_id === book.book_id
    ));
    if (stableIdIndex !== -1) {
        return {
            candidate: candidates[stableIdIndex],
            index: stableIdIndex,
            distance: getNormalizedDistance(book, candidates[stableIdIndex])
        };
    }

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
    if (!lastBookList.length) {
        return list.map(book => ({ ...book, render_key: book.book_id }));
    }

    const usedIndexes = new Set();
    return list.map(book => {
        const matched = findNearestPrevious(book, lastBookList, usedIndexes);
        if (!matched) return { ...book, render_key: book.book_id };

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

    trackedBook = null;
    return null;
}

function updateBookBox(box, book) {
    const tl = backendToScreen(book.normalized_x - book.normalized_w / 2, book.normalized_y - book.normalized_h / 2);
    const br = backendToScreen(book.normalized_x + book.normalized_w / 2, book.normalized_y + book.normalized_h / 2);
    const displayRect = getVideoDisplayRect();
    const left = Math.max(displayRect.left, Math.min(tl.x, displayRect.left + displayRect.width));
    const top = Math.max(displayRect.top, Math.min(tl.y, displayRect.top + displayRect.height));
    const right = Math.max(displayRect.left, Math.min(br.x, displayRect.left + displayRect.width));
    const bottom = Math.max(displayRect.top, Math.min(br.y, displayRect.top + displayRect.height));
    const isMatch = matchesTarget(book);

    box.className = `book-box${isMatch ? ' is-target' : ''}`;
    box.style.left = `${left}px`;
    box.style.top = `${top}px`;
    box.style.width = `${Math.max(2, right - left)}px`;
    box.style.height = `${Math.max(2, bottom - top)}px`;

    let label = box.querySelector('.book-box__label');
    if (!label) {
        label = document.createElement('div');
        label.className = 'book-box__label';
        box.appendChild(label);
    }
    const title = book.title || '识别中';
    const shortTitle = title.length > 10 ? `${title.slice(0, 8)}..` : title;
    label.textContent = `${shortTitle} ${Math.round(getOcrConfidence(book) * 100)}%`;
    return box;
}

function getOrCreateBookBox(book) {
    const key = book.render_key || book.book_id || `${book.normalized_x}:${book.normalized_y}`;
    let box = boxElements.get(key);
    if (!box) {
        box = document.createElement('div');
        box.dataset.bookId = key;
        document.body.appendChild(box);
        boxElements.set(key, box);
    }
    return updateBookBox(box, book);
}

function clearBookBoxesOnly() {
    boxElements.forEach(box => box.remove());
    boxElements.clear();
}

export function drawBookList(list) {
    if (!list?.length) {
        clearAllBookBoxes();
        return;
    }

    const renderedList = smoothBookList(list);
    lastBookList = renderedList.map(book => ({ ...book }));
    const activeKeys = new Set();
    renderedList.forEach(book => {
        const key = book.render_key || book.book_id || `${book.normalized_x}:${book.normalized_y}`;
        activeKeys.add(key);
        getOrCreateBookBox(book);
    });
    boxElements.forEach((box, key) => {
        if (!activeKeys.has(key)) {
            box.remove();
            boxElements.delete(key);
        }
    });
    const target = selectTrackedBook(renderedList);
    if (target) {
        const p = backendToScreen(target.normalized_x, target.normalized_y);
        updateArrow(p.x, p.y);
    } else {
        hideArrow();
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
