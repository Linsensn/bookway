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
    interval: 60,
    historyKey: 'bookway_cpu_ws_history',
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

function readHistory() {
    try {
        return JSON.parse(localStorage.getItem(API_CONFIG.historyKey) || '[]');
    } catch {
        return [];
    }
}

function writeHistory(history) {
    const nextHistory = history.slice(0, API_CONFIG.maxHistory);
    localStorage.setItem(API_CONFIG.historyKey, JSON.stringify(nextHistory));
    emitRecognitionEvent({ type: 'history', history: nextHistory });
}

export function saveRecognitionSnapshot(books, snapshot, targetTitle = '') {
    const completedBooks = books.filter(book => book.title && book.title !== '识别中');
    if (!completedBooks.length) return;

    const history = readHistory();
    history.unshift({
        id: `${Date.now()}_${Math.random().toString(16).slice(2)}`,
        device_id: deviceId,
        created_at: new Date().toISOString(),
        target_title: targetTitle,
        total: completedBooks.length,
        snapshot,
        books: completedBooks.map(book => ({
            book_id: book.book_id,
            title: book.title,
            author: book.author,
            cover_url: book.cover_url,
            recommendation: book.recommendation,
            yolo_confidence: book.yolo_confidence,
            ocr_confidence: book.ocr_confidence,
            search_level: book.search_level,
            title_similarity: book.title_similarity,
            is_target: book.is_target
        }))
    });
    writeHistory(history);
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

export function saveBookRecommendation(recordId, bookIndex, recommendation) {
    const history = readHistory();
    const record = history.find(item => item.id === recordId);
    const book = record?.books?.[bookIndex];
    if (!book) return;

    book.recommendation = recommendation;
    writeHistory(history);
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
    const recommendation = incoming.recommendation
        || previous.recommendation
        || recommendationByTitle.get(incoming.title)
        || '';

    currentBooks[idx] = {
        ...currentBooks[idx],
        ...incoming,
        recommendation,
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
    return readHistory();
}

export function clearRecognitionHistory() {
    localStorage.removeItem(API_CONFIG.historyKey);
    emitRecognitionEvent({ type: 'history', history: [] });
}
