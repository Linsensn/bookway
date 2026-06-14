/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\utils\api.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:17:52
 * @Desc    : YOLO 识别接口轮询
 */

import { getDeviceId, captureImage } from './camera.js'
import { drawBookList } from './book.js'
import { stopArrowAnimation } from './arrow.js'

export const API_CONFIG = {
    url: '/api/v1/cv/websocket/recognize/cpu',
    recommendationUrl: '/api/v1/llm/recommend',
    bookDetailUrl: '/api/v1/device/books',
    deviceDetailUrl: '/api/v1/device/devices',
    searchLogUrl: '/api/v1/device/search-logs',
    interval: 60,
    maxHistory: 12
};

let socket = null;
let frameTimer = null;
let reconnectTimer = null;
let active = false;
let sending = false;
let currentBooks = [];
let latestBooks = [];
let emptyFrameTimer = null;
let pendingFrameBlob = null;
let latestResultFrameBlob = null;
const bookStateById = new Map();
const recommendationByTitle = new Map();
let connectionOptions = {
    isActive: true,
    targetBook: '',
    enableLlmCorrection: true,
    enableLlmRecommendation: false
};

const deviceId = getDeviceId();
const bookDetailCache = new Map();
let historyCache = [];

async function requestJson(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            'X-Device-ID': deviceId,
            ...(options.headers || {})
        }
    });

    let payload;
    try {
        payload = await response.json();
    } catch {
        throw new Error(`服务返回了无法解析的数据（${response.status}）`);
    }

    if (!response.ok || payload.success === false) {
        throw new Error(payload.message || `请求失败（${response.status}）`);
    }
    return payload.data;
}

export async function getBookDetail(bookId) {
    if (bookId === null || bookId === undefined || bookId === '') {
        throw new Error('该识别结果未匹配正式书库');
    }
    const cacheKey = String(bookId);
    if (bookDetailCache.has(cacheKey)) return bookDetailCache.get(cacheKey);

    const detail = await requestJson(`${API_CONFIG.bookDetailUrl}/${encodeURIComponent(cacheKey)}`);
    bookDetailCache.set(cacheKey, detail);
    return detail;
}

export function getDeviceDetail() {
    return requestJson(`${API_CONFIG.deviceDetailUrl}/${encodeURIComponent(deviceId)}`);
}

function getDeviceEnvironment() {
    const ua = navigator.userAgent || '';
    const osType = /Android\s([\d.]+)/i.test(ua)
        ? `Android ${RegExp.$1}`
        : /iPhone OS ([\d_]+)/i.test(ua)
            ? `iOS ${RegExp.$1.replace(/_/g, '.')}`
            : /Windows NT 10\.0/i.test(ua)
                ? 'Windows 10/11'
                : /Mac OS X ([\d_]+)/i.test(ua)
                    ? `macOS ${RegExp.$1.replace(/_/g, '.')}`
                    : navigator.platform || '未知';
    const browserType = /Edg\/([\d.]+)/i.test(ua)
        ? `Edge ${RegExp.$1}`
        : /Chrome\/([\d.]+)/i.test(ua)
            ? `Chrome ${RegExp.$1}`
            : /Firefox\/([\d.]+)/i.test(ua)
                ? `Firefox ${RegExp.$1}`
                : /Version\/([\d.]+).*Safari/i.test(ua)
                    ? `Safari ${RegExp.$1}`
                    : '未知';
    return { os_type: osType.slice(0, 50), browser_type: browserType.slice(0, 50) };
}

export function registerOrUpdateDevice() {
    return requestJson(API_CONFIG.deviceDetailUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            device_id: deviceId,
            ...getDeviceEnvironment()
        })
    });
}

function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
}

function getWsUrl() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = new URL(API_CONFIG.url, window.location.href);
    url.protocol = protocol;
    url.searchParams.set('device_id', deviceId);
    url.searchParams.set('is_active', String(connectionOptions.isActive));
    url.searchParams.set('target_book', connectionOptions.targetBook);
    url.searchParams.set('enable_llm_correction', String(connectionOptions.enableLlmCorrection));
    url.searchParams.set('enable_llm_recommendation', String(connectionOptions.enableLlmRecommendation));
    return url.toString();
}

function emitRecognitionEvent(detail) {
    window.dispatchEvent(new CustomEvent('bookway:recognition', { detail }));
}

function mapSearchLog(log) {
    return {
        id: String(log.id),
        device_id: log.device_id,
        created_at: log.created_at,
        target_title: log.search_keyword || '',
        total: log.total_books || 0,
        snapshot: log.snapshot || '',
        process_time_ms: log.process_time_ms,
        books: Array.isArray(log.recognized_books) ? log.recognized_books : []
    };
}

function updateHistoryCache(history) {
    historyCache = history.slice(0, API_CONFIG.maxHistory);
    emitRecognitionEvent({ type: 'history', history: getRecognitionHistory() });
}

export async function loadRecognitionHistory() {
    const query = new URLSearchParams({ page: '1', page_size: String(API_CONFIG.maxHistory) });
    const page = await requestJson(`${API_CONFIG.searchLogUrl}/list?${query}`);
    updateHistoryCache((page?.list || []).map(mapSearchLog));
    return getRecognitionHistory();
}

export async function saveRecognitionSnapshot(books, snapshot, targetTitle = '') {
    const completedBooks = books.filter(book => book.title && book.title !== '识别中');
    if (!completedBooks.length) return null;
    const environment = getDeviceEnvironment();
    const payload = {
        device_id: deviceId,
        search_keyword: targetTitle || null,
        snapshot,
        ...environment,
        is_success: true,
        target_found: completedBooks.some(book => book.is_target === true),
        total_books: completedBooks.length,
        recognized_books: completedBooks.map(book => ({
            book_id: book.book_id,
            matched_book_id: book.matched_book_id ?? null,
            title: book.title,
            author: book.author,
            recommendation: book.recommendation,
            yolo_confidence: book.yolo_confidence,
            ocr_confidence: book.ocr_confidence,
            search_level: book.search_level,
            title_similarity: book.title_similarity,
            is_target: book.is_target,
            normalized_x: book.normalized_x,
            normalized_y: book.normalized_y,
            normalized_w: book.normalized_w,
            normalized_h: book.normalized_h
        }))
    };
    const saved = await requestJson(API_CONFIG.searchLogUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });
    updateHistoryCache([mapSearchLog(saved), ...historyCache]);
    return saved;
}

export async function requestBookRecommendation(bookTitle, author = '未知') {
    const formData = new FormData();
    formData.append('book_title', bookTitle);
    formData.append('author', author || '未知');

    const response = await fetch(API_CONFIG.recommendationUrl, {
        method: 'POST',
        headers: {
            'X-Device-ID': deviceId
        },
        body: formData
    });

    let payload;
    try {
        payload = await response.json();
    } catch {
        throw new Error('推荐服务返回了无法解析的数据');
    }

    if (!response.ok || payload.success === false) {
        throw new Error(payload.message || '推荐服务暂时不可用');
    }

    const recommendation = payload.data?.recommendation?.trim();
    if (!recommendation) throw new Error('暂未生成有效推荐语');
    return recommendation;
}

export async function saveBookRecommendation(recordId, bookIndex, recommendation) {
    const record = historyCache.find(item => item.id === String(recordId));
    const book = record?.books?.[bookIndex];
    if (!book) return null;

    record.books = record.books.map((item, index) => (
        index === bookIndex ? { ...item, recommendation } : { ...item }
    ));
    updateHistoryCache(historyCache);
    return record;
}

function scheduleNextFrame() {
    if (!active || sending) return;
    clearTimeout(frameTimer);
    frameTimer = setTimeout(sendFrame, API_CONFIG.interval);
}

function buildYoloBook(box) {
    const previous = box.content_changed ? {} : (bookStateById.get(box.book_id) || {});
    const rememberedRecommendation = previous.recommendation
        || recommendationByTitle.get(previous.title)
        || '';
    return {
        ...previous,
        book_id: box.book_id,
        title: previous.title || '识别中',
        author: previous.author || '待检索',
        cover_url: previous.cover_url || '',
        recommendation: rememberedRecommendation,
        recommendation_status: previous.recommendation_status || 'idle',
        normalized_x: box.normalized_x,
        normalized_y: box.normalized_y,
        normalized_w: box.normalized_w,
        normalized_h: box.normalized_h,
        yolo_confidence: box.yolo_confidence || 0,
        ocr_confidence: previous.ocr_confidence || 0,
        search_level: previous.search_level || 'PRIMARY',
        title_similarity: previous.title_similarity || 0,
        is_target: previous.is_target === true
    };
}

function mergeProcessingEvent(payload) {
    const idx = currentBooks.findIndex(book => book.book_id === payload.book_id);
    if (idx === -1) return;

    const previous = currentBooks[idx];
    const incoming = payload.data || {};
    const matchedBookId = incoming.matched_book_id
        ?? incoming.library_book_id
        ?? incoming.book_id
        ?? previous.matched_book_id
        ?? previous.library_book_id
        ?? null;
    const recommendation = incoming.recommendation
        || previous.recommendation
        || recommendationByTitle.get(incoming.title)
        || '';

    currentBooks[idx] = {
        ...currentBooks[idx],
        ...incoming,
        recommendation,
        matched_book_id: matchedBookId,
        is_target: incoming.is_target === true,
        book_id: payload.book_id
    };
    bookStateById.set(payload.book_id, { ...currentBooks[idx] });
    if (currentBooks[idx].title && recommendation) {
        recommendationByTitle.set(currentBooks[idx].title, recommendation);
    }
    latestBooks = [...currentBooks];
}

function handleServerEvent(payload) {
    const eventName = payload.event;

    if (eventName === 'empty') {
        sending = false;
        setText('status', '检测中');
        setText('debug', payload.msg || '未检测到书脊');
        clearTimeout(emptyFrameTimer);
        emptyFrameTimer = setTimeout(() => {
            currentBooks = [];
            latestBooks = [];
            drawBookList([]);
            emitRecognitionEvent({ type: 'empty', books: [] });
        }, 900);
        scheduleNextFrame();
        return;
    }

    if (eventName === 'yolo_done') {
        clearTimeout(emptyFrameTimer);
        emptyFrameTimer = null;
        latestResultFrameBlob = pendingFrameBlob;
        currentBooks = (payload.data || []).map(buildYoloBook);
        currentBooks.forEach(book => bookStateById.set(book.book_id, { ...book }));
        latestBooks = [...currentBooks];
        drawBookList(latestBooks);
        setText('status', '已定位');
        setText('debug', `YOLO 检测到 ${payload.total || 0} 本`);
        emitRecognitionEvent({ type: 'yolo_done', total: payload.total || 0, books: latestBooks });
        return;
    }

    if (eventName === 'processing') {
        mergeProcessingEvent(payload);
        drawBookList(latestBooks);
        const book = latestBooks.find(item => item.book_id === payload.book_id);
        const title = book?.title || '未知书名';
        const conf = Math.round((book?.ocr_confidence || 0) * 100);
        setText('status', `识别 ${payload.index || ''}`);
        setText('debug', `${title.slice(0, 12)} ${conf}%`);
        emitRecognitionEvent({ type: 'processing', book, books: latestBooks });
        return;
    }

    if (eventName === 'end') {
        sending = false;
        latestBooks = [...currentBooks];
        setText('status', '检测中');
        setText('debug', `完成 ${payload.total_processed || 0} 本 / ${payload.process_time_ms || 0}ms`);
        emitRecognitionEvent({ type: 'end', books: latestBooks, event: payload });
        scheduleNextFrame();
        return;
    }

    if (eventName === 'error') {
        sending = false;
        setText('status', '识别异常');
        setText('debug', payload.msg || '服务端异常');
        emitRecognitionEvent({ type: 'error', event: payload });
        scheduleNextFrame();
    }
}

function connectSocket() {
    if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
        return;
    }

    const currentSocket = new WebSocket(getWsUrl());
    socket = currentSocket;
    currentSocket.binaryType = 'arraybuffer';

    currentSocket.addEventListener('open', () => {
        if (socket !== currentSocket || !active) return;
        setText('status', '检测中');
        setText('debug', '已连接');
        emitRecognitionEvent({ type: 'connection', connected: true });
        scheduleNextFrame();
    });

    currentSocket.addEventListener('message', event => {
        if (socket !== currentSocket || !active) return;
        try {
            handleServerEvent(JSON.parse(event.data));
        } catch (error) {
            setText('debug', '服务端消息格式异常');
            console.error(error);
        }
    });

    currentSocket.addEventListener('close', () => {
        if (socket !== currentSocket) return;
        socket = null;
        emitRecognitionEvent({ type: 'connection', connected: false });
        if (!active) return;
        setText('status', '重连');
        setText('debug', '连接断开');
        reconnectTimer = setTimeout(connectSocket, 1200);
    });

    currentSocket.addEventListener('error', () => {
        if (socket !== currentSocket || !active) return;
        setText('status', '连接异常');
        setText('debug', '连接错误');
    });
}

export async function sendFrame() {
    if (!active || sending) return;

    const video = document.getElementById('camera-video');
    if (!video || video.readyState < 2) {
        setText('debug', '等待摄像头画面');
        scheduleNextFrame();
        return;
    }

    if (!socket || socket.readyState !== WebSocket.OPEN) {
        connectSocket();
        return;
    }

    try {
        sending = true;
        const blob = await captureImage(video);
        pendingFrameBlob = blob;
        socket.send(await blob.arrayBuffer());
    } catch (error) {
        sending = false;
        setText('status', '截图异常');
        setText('debug', error.message || '截图失败');
        scheduleNextFrame();
    }
}

export function startApiPolling(options = {}) {
    stopApiPolling();
    connectionOptions = {
        ...connectionOptions,
        ...options
    };
    active = true;
    sending = false;
    currentBooks = [];
    latestBooks = [];
    pendingFrameBlob = null;
    latestResultFrameBlob = null;
    bookStateById.clear();
    recommendationByTitle.clear();
    pendingFrameBlob = null;
    latestResultFrameBlob = null;
    connectSocket();
}

export function stopApiPolling() {
    active = false;
    sending = false;
    clearTimeout(frameTimer);
    clearTimeout(reconnectTimer);
    clearTimeout(emptyFrameTimer);
    frameTimer = null;
    reconnectTimer = null;
    emptyFrameTimer = null;
    bookStateById.clear();
    recommendationByTitle.clear();
    if (socket) {
        const closingSocket = socket;
        socket = null;
        closingSocket.close();
    }
    stopArrowAnimation();
}

export function getLatestBooks() {
    return [...latestBooks];
}

export function getLatestResultFrameBlob() {
    return latestResultFrameBlob;
}

export function getRecognitionHistory() {
    return historyCache.map(record => ({
        ...record,
        books: (record.books || []).map(book => ({ ...book }))
    }));
}

export async function deleteRecognitionHistory(recordId) {
    await requestJson(`${API_CONFIG.searchLogUrl}/${encodeURIComponent(recordId)}`, {
        method: 'DELETE'
    });
    updateHistoryCache(historyCache.filter(item => item.id !== String(recordId)));
}

export async function clearRecognitionHistory() {
    const batchSize = 100;
    while (true) {
        const query = new URLSearchParams({ page: '1', page_size: String(batchSize) });
        const page = await requestJson(`${API_CONFIG.searchLogUrl}/list?${query}`);
        const records = page?.list || [];
        if (!records.length) break;

        await Promise.all(records.map(record => (
            requestJson(`${API_CONFIG.searchLogUrl}/${encodeURIComponent(record.id)}`, {
                method: 'DELETE'
            })
        )));
        if (records.length < batchSize) break;
    }
    updateHistoryCache([]);
}
