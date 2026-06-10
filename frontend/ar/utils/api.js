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
    interval: 220,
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
            yolo_confidence: book.yolo_confidence,
            ocr_confidence: book.ocr_confidence,
            search_level: book.search_level
        }))
    });
    writeHistory(history);
}

function scheduleNextFrame() {
    if (!active || sending) return;
    clearTimeout(frameTimer);
    frameTimer = setTimeout(sendFrame, API_CONFIG.interval);
}

function buildYoloBook(box) {
    return {
        book_id: box.book_id,
        title: '识别中',
        author: '待检索',
        cover_url: '',
        recommendation: '',
        normalized_x: box.normalized_x,
        normalized_y: box.normalized_y,
        normalized_w: box.normalized_w,
        normalized_h: box.normalized_h,
        yolo_confidence: box.yolo_confidence || 0,
        ocr_confidence: 0,
        search_level: 1
    };
}

function mergeProcessingEvent(payload) {
    const idx = currentBooks.findIndex(book => book.book_id === payload.book_id);
    if (idx === -1) return;

    currentBooks[idx] = {
        ...currentBooks[idx],
        ...(payload.data || {}),
        book_id: payload.book_id
    };
    latestBooks = [...currentBooks];
}

function handleServerEvent(payload) {
    const eventName = payload.event;

    if (eventName === 'empty') {
        sending = false;
        currentBooks = [];
        latestBooks = [];
        drawBookList([]);
        setText('status', '检测中');
        setText('debug', payload.msg || '未检测到书脊');
        emitRecognitionEvent({ type: 'empty', books: [] });
        scheduleNextFrame();
        return;
    }

    if (eventName === 'yolo_done') {
        currentBooks = (payload.data || []).map(buildYoloBook);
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

    socket = new WebSocket(getWsUrl());
    socket.binaryType = 'arraybuffer';

    socket.addEventListener('open', () => {
        setText('status', '检测中');
        setText('debug', '已连接');
        emitRecognitionEvent({ type: 'connection', connected: true });
        scheduleNextFrame();
    });

    socket.addEventListener('message', event => {
        try {
            handleServerEvent(JSON.parse(event.data));
        } catch (error) {
            setText('debug', '服务端消息格式异常');
            console.error(error);
        }
    });

    socket.addEventListener('close', () => {
        emitRecognitionEvent({ type: 'connection', connected: false });
        if (!active) return;
        setText('status', '重连');
        setText('debug', '连接断开');
        reconnectTimer = setTimeout(connectSocket, 1200);
    });

    socket.addEventListener('error', () => {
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
        socket.send(await blob.arrayBuffer());
    } catch (error) {
        sending = false;
        setText('status', '截图异常');
        setText('debug', error.message || '截图失败');
        scheduleNextFrame();
    }
}

export function startApiPolling() {
    stopApiPolling();
    active = true;
    sending = false;
    currentBooks = [];
    latestBooks = [];
    connectSocket();
}

export function stopApiPolling() {
    active = false;
    sending = false;
    clearTimeout(frameTimer);
    clearTimeout(reconnectTimer);
    frameTimer = null;
    reconnectTimer = null;
    if (socket) {
        socket.close();
        socket = null;
    }
    stopArrowAnimation();
}

export function getLatestBooks() {
    return [...latestBooks];
}

export function getRecognitionHistory() {
    return readHistory();
}

export function clearRecognitionHistory() {
    localStorage.removeItem(API_CONFIG.historyKey);
    emitRecognitionEvent({ type: 'history', history: [] });
}
