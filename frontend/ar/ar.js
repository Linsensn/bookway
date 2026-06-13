/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar.js
 * @Author  : 孔令哲
 * @Date    : 2026-05-10 15:15:16
 * @Desc    : AR 页面主逻辑入口
 */

import { initArrow, clearAllBookBoxes } from './utils/arrow.js'
import {
    startApiPolling,
    stopApiPolling,
    getLatestBooks,
    getLatestResultFrameBlob,
    getRecognitionHistory,
    clearRecognitionHistory,
    saveRecognitionSnapshot,
    requestBookRecommendation,
    saveBookRecommendation
} from './utils/api.js'
import { getDeviceId } from './utils/camera.js'
import { setSearchTarget } from './utils/book.js'

const video = document.getElementById('camera-video');
const statusDiv = document.getElementById('status');
const debugDiv = document.getElementById('debug');
const landscapeHint = document.getElementById('landscapeHint');
const connectionState = document.getElementById('connectionState');
const searchSheet = document.getElementById('searchSheet');
const searchInput = document.getElementById('searchInput');
const llmCorrectionToggle = document.getElementById('llmCorrectionToggle');
const targetWidget = document.getElementById('targetWidget');
const targetTitleEl = document.getElementById('targetTitle');
const targetStateEl = document.getElementById('targetState');
const quickResults = document.getElementById('quickResults');
const arGuide = document.getElementById('arGuide');
const arErrorModal = document.getElementById('arErrorModal');
const arErrorTitle = document.getElementById('arErrorTitle');
const arErrorMessage = document.getElementById('arErrorMessage');
const arErrorDetail = document.getElementById('arErrorDetail');

let currentStream = null;
let detectActive = false;
let pendingStatusTimer = null;
let latestBooks = [];
let targetTitle = '';
let detectionPausedForSearch = false;
const expandedHistoryRecords = new Set();
const expandedRecommendationKeys = new Set();
const pendingRecommendationKeys = new Set();
const recommendationErrors = new Map();

function getRecognitionOptions() {
    const enableAi = llmCorrectionToggle?.checked !== false;
    return {
        isActive: true,
        targetBook: targetTitle,
        enableLlmCorrection: enableAi,
        enableLlmRecommendation: false
    };
}

function hideArError() {
    arErrorModal?.classList.remove('is-open');
}

function showArError(title, message, detail) {
    if (!arErrorModal) return;
    arErrorTitle.textContent = title;
    arErrorMessage.textContent = message;
    arErrorDetail.textContent = detail;
    arErrorModal.classList.add('is-open');
}

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function normalizeText(value) {
    return String(value || '').trim().toLowerCase().replace(/\s+/g, '');
}

function isSearchingBook(book) {
    return book?.is_target === true;
}

function getCompletedBooks() {
    return latestBooks.filter(book => book.title && book.title !== '识别中');
}

function updateTargetWidget(stateText) {
    targetTitleEl.textContent = targetTitle || '未设置';
    targetStateEl.textContent = stateText || (targetTitle ? '寻找中' : '待搜索');
    targetWidget.classList.toggle('has-target', Boolean(targetTitle));
    document.getElementById('profileTargetTitle').textContent = targetTitle || '未设置';
}

async function lockLandscape() {
    try {
        if (screen.orientation && screen.orientation.lock) {
            await screen.orientation.lock('landscape');
        }
    } catch {
        // Browser support is optional.
    }
}

function checkOrientation() {
    if (!landscapeHint) return;
    const isPortrait = window.innerHeight > window.innerWidth;
    landscapeHint.style.display = detectActive && isPortrait ? 'flex' : 'none';
}

function restoreStatus() {
    if (pendingStatusTimer) {
        clearTimeout(pendingStatusTimer);
        pendingStatusTimer = null;
    }
    statusDiv.textContent = detectActive ? '检测中' : '输入书名';
}

function setTemporaryStatus(text, duration = 1200) {
    if (pendingStatusTimer) clearTimeout(pendingStatusTimer);
    statusDiv.textContent = text;
    pendingStatusTimer = setTimeout(() => restoreStatus(), duration);
}

async function startCamera() {
    try {
        if (currentStream) {
            currentStream.getTracks().forEach(track => track.stop());
        }

        const stream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: { ideal: 'environment' },
                width: { ideal: 1920 },
                height: { ideal: 1080 },
                aspectRatio: { ideal: 16 / 9 }
            }
        });

        currentStream = stream;
        video.srcObject = stream;

        await new Promise(resolve => {
            video.onloadedmetadata = () => {
                video.play();
                resolve();
            };
        });

        statusDiv.textContent = '检测中';
        debugDiv.textContent = '摄像头已启动';
        return true;
    } catch (error) {
        statusDiv.textContent = '无权限';
        debugDiv.textContent = '请允许摄像头权限';
        showArError(
            '摄像头启动失败',
            '无法打开摄像头，请允许浏览器摄像头权限。',
            error.message || '请检查系统权限或刷新页面后重试。'
        );
        detectActive = false;
        return false;
    }
}

function stopCamera() {
    if (currentStream) {
        currentStream.getTracks().forEach(track => track.stop());
        currentStream = null;
    }
    video.srcObject = null;
}

async function startDetection() {
    if (!targetTitle) {
        openSearchSheet();
        return;
    }

    detectActive = true;
    await lockLandscape();
    checkOrientation();

    const cameraReady = await startCamera();
    if (!cameraReady) return;

    initArrow(video);
    startApiPolling(getRecognitionOptions());
    updateTargetWidget('寻找中');
}

function stopDetection() {
    detectActive = false;
    detectionPausedForSearch = false;
    checkOrientation();
    stopApiPolling();
    clearAllBookBoxes();
    stopCamera();
    statusDiv.textContent = '输入书名';
    debugDiv.textContent = '待搜索';
}

function openSearchSheet() {
    closeGuide();
    if (detectActive && !detectionPausedForSearch) {
        stopApiPolling();
        clearAllBookBoxes();
        detectionPausedForSearch = true;
        statusDiv.textContent = '已暂停';
        debugDiv.textContent = '关闭搜索窗口后继续识别';
    }
    searchSheet.classList.add('is-open');
    renderQuickResults();
    window.setTimeout(() => searchInput?.focus(), 50);
}

function closeSearchSheet(resumeDetection = true) {
    searchSheet.classList.remove('is-open');
    if (resumeDetection && detectionPausedForSearch && detectActive && targetTitle) {
        detectionPausedForSearch = false;
        initArrow(video);
        startApiPolling(getRecognitionOptions());
        statusDiv.textContent = '检测中';
        debugDiv.textContent = `正在寻找：${targetTitle}`;
    }
}

async function applySearchTarget() {
    const nextTarget = searchInput.value.trim();
    if (!nextTarget) return;

    targetTitle = nextTarget;
    setSearchTarget(targetTitle);
    closeSearchSheet(false);
    updateTargetWidget('准备识别');
    debugDiv.textContent = `正在寻找：${targetTitle}`;

    if (detectActive) {
        detectionPausedForSearch = false;
        initArrow(video);
        startApiPolling(getRecognitionOptions());
    } else {
        await startDetection();
    }
}

function clearTarget() {
    targetTitle = '';
    searchInput.value = '';
    setSearchTarget('');
    latestBooks = [];
    detectionPausedForSearch = false;
    updateTargetWidget('待搜索');
    stopDetection();
}

function closeGuide() {
    arGuide?.classList.remove('is-open');
}

function showGuideIfNeeded() {
    arGuide?.classList.add('is-open');
}

function bindTestButtons() {
    document.getElementById('clearBtn')?.addEventListener('click', clearTarget);
    document.getElementById('saveBtn')?.addEventListener('click', saveCurrentRecord);
}

function formatPercent(value) {
    return `${Math.round((value || 0) * 100)}%`;
}

function getSearchLevelLabel(level) {
    return {
        SQL: '精确检索',
        Levenshtein: '模糊检索',
        LLM: 'LLM 纠错',
        PRIMARY: 'OCR 原始结果'
    }[level] || level || '未知来源';
}

function drawSnapshotBox(ctx, book, canvasWidth, canvasHeight) {
    const isMatch = isSearchingBook(book);
    const color = isMatch ? '#ffcc00' : '#21f58b';
    const x = (book.normalized_x - book.normalized_w / 2) * canvasWidth;
    const y = (book.normalized_y - book.normalized_h / 2) * canvasHeight;
    const w = book.normalized_w * canvasWidth;
    const h = book.normalized_h * canvasHeight;
    const title = book.title || '识别中';
    const shortTitle = title.length > 12 ? `${title.slice(0, 10)}..` : title;
    const label = `${shortTitle} ${formatPercent(book.ocr_confidence)}`;

    ctx.strokeStyle = color;
    ctx.lineWidth = isMatch ? 5 : 4;
    ctx.strokeRect(x, y, w, h);
    ctx.font = '20px sans-serif';
    const labelWidth = Math.min(ctx.measureText(label).width + 18, canvasWidth - x);
    ctx.fillStyle = isMatch ? 'rgba(120,82,0,0.86)' : 'rgba(0,0,0,0.72)';
    ctx.fillRect(x, Math.max(0, y - 28), labelWidth, 28);
    ctx.fillStyle = color;
    ctx.fillText(label, x + 8, Math.max(20, y - 8));
}

function loadBlobImage(blob) {
    return new Promise((resolve, reject) => {
        const image = new Image();
        const objectUrl = URL.createObjectURL(blob);
        image.onload = () => {
            URL.revokeObjectURL(objectUrl);
            resolve(image);
        };
        image.onerror = () => {
            URL.revokeObjectURL(objectUrl);
            reject(new Error('识别帧读取失败'));
        };
        image.src = objectUrl;
    });
}

async function captureCurrentScene(books) {
    const resultFrame = getLatestResultFrameBlob();
    if (!resultFrame && (!video.videoWidth || !video.videoHeight)) return '';

    let source = video;
    let sourceWidth = video.videoWidth;
    let sourceHeight = video.videoHeight;

    if (resultFrame) {
        source = typeof createImageBitmap === 'function'
            ? await createImageBitmap(resultFrame)
            : await loadBlobImage(resultFrame);
        sourceWidth = source.width || source.naturalWidth;
        sourceHeight = source.height || source.naturalHeight;
    }

    const maxLongSide = 960;
    const scale = Math.min(1, maxLongSide / Math.max(sourceWidth, sourceHeight));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(sourceWidth * scale);
    canvas.height = Math.round(sourceHeight * scale);

    const ctx = canvas.getContext('2d');
    ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
    books.forEach(book => drawSnapshotBox(ctx, book, canvas.width, canvas.height));
    if (source !== video && typeof source.close === 'function') source.close();

    return canvas.toDataURL('image/jpeg', 0.72);
}

async function saveCurrentRecord() {
    latestBooks = getLatestBooks();
    const completedBooks = latestBooks.filter(book => book.title && book.title !== '识别中');
    if (!completedBooks.length) {
        debugDiv.textContent = '暂无可保存结果';
        setTemporaryStatus('暂无结果');
        return;
    }

    const booksToSave = latestBooks.map(book => ({ ...book }));
    let snapshot = '';
    try {
        snapshot = await captureCurrentScene(booksToSave);
    } catch (error) {
        showArError('保存失败', '无法读取本次识别对应的画面。', error.message || '请稍后重试。');
        return;
    }
    saveRecognitionSnapshot(booksToSave, snapshot, targetTitle);
    debugDiv.textContent = '已保存';
    setTemporaryStatus('已保存');
    await switchView('history');
}

function renderQuickResults() {
    const historyBooks = getRecognitionHistory().flatMap(item => item.books || []);
    const source = [...getCompletedBooks(), ...historyBooks];
    const keyword = normalizeText(searchInput.value);
    const filtered = keyword
        ? source.filter(book => normalizeText(`${book.title || ''}${book.author || ''}`).includes(keyword))
        : source.slice(0, 6);

    if (!filtered.length) {
        quickResults.innerHTML = '<div class="empty-state compact">暂无可选记录</div>';
        return;
    }

    quickResults.innerHTML = filtered.slice(0, 6).map(book => `
        <button class="quick-result" type="button" data-title="${escapeHtml(book.title || '')}">
            <strong>${escapeHtml(book.title || '未知书名')}</strong>
            <span>${escapeHtml(book.author || '待检索')} · OCR ${formatPercent(book.ocr_confidence)}</span>
        </button>
    `).join('');
}

function renderHistory() {
    const container = document.getElementById('historyList');
    const history = getRecognitionHistory().filter(item => item.snapshot);
    if (!container) return;

    if (!history.length) {
        container.innerHTML = '<div class="empty-state">暂无保存记录</div>';
        updateProfile();
        return;
    }

    container.innerHTML = history.map(item => {
        const recordExpanded = expandedHistoryRecords.has(item.id);
        const targetBook = (item.books || []).find(book => book.is_target === true);
        const targetCoverUrl = targetBook?.cover_url || '';
        return `
        <article class="history-card saved-record">
            ${item.snapshot ? `
                <button class="saved-record__snapshot" type="button" data-record-id="${escapeHtml(item.id)}"
                    aria-expanded="${recordExpanded}">
                    <img src="${item.snapshot}" alt="保存的识别画面">
                    <span>${recordExpanded ? '收起识别书籍' : `查看识别到的 ${item.total || 0} 本书`}</span>
                </button>
            ` : ''}
            <div class="saved-record__summary">
                <div class="saved-record__target-cover${targetCoverUrl ? ' has-cover' : ''}">
                    ${targetCoverUrl ? `<img src="${escapeHtml(targetCoverUrl)}" alt="${escapeHtml(item.target_title || '目标书籍')}封面">` : ''}
                    <span>暂无封面</span>
                </div>
                <div class="saved-record__meta">
                    <span>目标书籍</span>
                    <h3>${escapeHtml(item.target_title || '未设置目标')}</h3>
                    <p>${escapeHtml(new Date(item.created_at).toLocaleString())} · ${item.total || 0} 本</p>
                </div>
            </div>
            <div class="saved-books" ${recordExpanded ? '' : 'hidden'}>
                ${(item.books || []).map((book, bookIndex) => {
                    const recommendationKey = `${item.id}:${bookIndex}`;
                    const recommendationExpanded = expandedRecommendationKeys.has(recommendationKey);
                    const recommendationPending = pendingRecommendationKeys.has(recommendationKey);
                    const recommendationError = recommendationErrors.get(recommendationKey);
                    return `
                    <div class="saved-book${book.is_target ? ' is-target' : ''}">
                        <button class="saved-book__title" type="button" data-record-id="${escapeHtml(item.id)}"
                            data-book-index="${bookIndex}" aria-expanded="${recommendationExpanded}">
                            <strong>${escapeHtml(book.title || '未知书名')}</strong>
                            <span>${recommendationExpanded ? '收起 AI 推荐' : '查看 AI 推荐'}</span>
                        </button>
                        <div class="saved-book__detail" ${recommendationExpanded ? '' : 'hidden'}>
                            <span>${escapeHtml(book.author || '作者未知')} · ${escapeHtml(getSearchLevelLabel(book.search_level))}</span>
                            <span>OCR ${formatPercent(book.ocr_confidence)} · 相似度 ${formatPercent(book.title_similarity)}</span>
                            <p class="saved-book__recommendation${recommendationPending ? ' is-loading' : ''}">
                                ${recommendationPending
                                    ? 'AI 正在生成推荐语...'
                                    : escapeHtml(book.recommendation || recommendationError || '点击书名后生成 AI 推荐语')}
                            </p>
                        </div>
                    </div>
                `}).join('')}
            </div>
        </article>
    `}).join('');

    container.querySelectorAll('.saved-record__target-cover img').forEach(image => {
        image.addEventListener('error', () => {
            image.parentElement?.classList.remove('has-cover');
            image.remove();
        }, { once: true });
    });
    updateProfile();
}

async function handleHistoryClick(event) {
    const snapshotButton = event.target.closest('.saved-record__snapshot');
    if (snapshotButton) {
        const recordId = snapshotButton.dataset.recordId;
        if (expandedHistoryRecords.has(recordId)) expandedHistoryRecords.delete(recordId);
        else expandedHistoryRecords.add(recordId);
        renderHistory();
        return;
    }

    const titleButton = event.target.closest('.saved-book__title');
    if (!titleButton) return;

    const recordId = titleButton.dataset.recordId;
    const bookIndex = Number(titleButton.dataset.bookIndex);
    const recommendationKey = `${recordId}:${bookIndex}`;
    const record = getRecognitionHistory().find(item => item.id === recordId);
    const book = record?.books?.[bookIndex];
    if (!book?.title) return;

    if (expandedRecommendationKeys.has(recommendationKey)) {
        expandedRecommendationKeys.delete(recommendationKey);
        renderHistory();
        return;
    }

    expandedRecommendationKeys.add(recommendationKey);
    if (book.recommendation || pendingRecommendationKeys.has(recommendationKey)) {
        renderHistory();
        return;
    }

    pendingRecommendationKeys.add(recommendationKey);
    recommendationErrors.delete(recommendationKey);
    renderHistory();
    try {
        const recommendation = await requestBookRecommendation(book.title, book.author);
        saveBookRecommendation(recordId, bookIndex, recommendation);
    } catch (error) {
        recommendationErrors.set(recommendationKey, error.message || '生成失败，收起后可重新点击尝试');
        showArError('推荐生成失败', `暂时无法生成《${book.title}》的推荐语。`, error.message || '请稍后重试。');
    } finally {
        pendingRecommendationKeys.delete(recommendationKey);
        renderHistory();
    }
}

function updateProfile() {
    document.getElementById('profileDeviceId').textContent = getDeviceId();
    document.getElementById('profileTargetTitle').textContent = targetTitle || '未设置';
    document.getElementById('profileHistoryCount').textContent = `${getRecognitionHistory().length} 条`;
}

async function switchView(name) {
    const wasDetect = document.getElementById('view-detect')?.classList.contains('is-active');
    document.body.dataset.arView = name;

    document.querySelectorAll('.app-view').forEach(view => {
        view.classList.toggle('is-active', view.dataset.view === name);
    });
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('is-active', btn.dataset.tab === name);
    });

    if (wasDetect && name !== 'detect') {
        stopDetection();
    }

    if (name === 'detect') {
        if (targetTitle && !detectActive) await startDetection();
    } else if (name === 'history') {
        renderHistory();
    } else if (name === 'profile') {
        updateProfile();
    }
}

function bindNavigation() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchView(btn.dataset.tab));
    });
    document.getElementById('backHomeBtn')?.addEventListener('click', () => {
        window.location.href = '/';
    });
    document.getElementById('arHomeBtn')?.addEventListener('click', () => {
        window.location.href = '/';
    });
}

function bindSearch() {
    document.getElementById('openSearchBtn')?.addEventListener('click', openSearchSheet);
    document.getElementById('closeSearchBtn')?.addEventListener('click', closeSearchSheet);
    document.getElementById('startSearchBtn')?.addEventListener('click', applySearchTarget);
    document.getElementById('arGuideStart')?.addEventListener('click', openSearchSheet);
    arGuide?.addEventListener('click', event => {
        if (event.target === arGuide) closeGuide();
    });
    searchInput?.addEventListener('input', renderQuickResults);
    searchInput?.addEventListener('keydown', event => {
        if (event.key === 'Enter') applySearchTarget();
        if (event.key === 'Escape') closeSearchSheet();
    });
    quickResults?.addEventListener('click', event => {
        const item = event.target.closest('.quick-result');
        if (!item) return;
        searchInput.value = item.dataset.title || '';
        applySearchTarget();
    });
    searchSheet?.addEventListener('click', event => {
        if (event.target === searchSheet) closeSearchSheet();
    });
}

function bindPanelActions() {
    document.getElementById('historyList')?.addEventListener('click', handleHistoryClick);
    document.getElementById('refreshHistoryBtn')?.addEventListener('click', renderHistory);
    document.getElementById('clearHistoryBtn')?.addEventListener('click', () => {
        expandedHistoryRecords.clear();
        expandedRecommendationKeys.clear();
        pendingRecommendationKeys.clear();
        recommendationErrors.clear();
        clearRecognitionHistory();
        renderHistory();
        renderQuickResults();
    });
}

function bindRecognitionEvents() {
    window.addEventListener('bookway:recognition', event => {
        const detail = event.detail || {};

        if (detail.type === 'connection') {
            if (connectionState) {
                connectionState.textContent = detail.connected ? '已连接' : '未连接';
            }
        }

        if (['yolo_done', 'processing', 'end', 'empty'].includes(detail.type)) {
            latestBooks = detail.books || getLatestBooks();
            const matches = latestBooks.filter(isSearchingBook);

            if (matches.length) {
                const best = matches[0];
                const suffix = matches.length > 1 ? `，共 ${matches.length} 本` : '';
                updateTargetWidget(`已找到 ${formatPercent(best.ocr_confidence)}${suffix}`);
                debugDiv.textContent = `找到：${best.title}${suffix}`;
            } else if (targetTitle && detail.type !== 'empty') {
                updateTargetWidget('寻找中');
            } else if (detail.type === 'empty') {
                updateTargetWidget(targetTitle ? '未发现书脊' : '待搜索');
            }

            updateProfile();
        }

        if (detail.type === 'history') {
            renderHistory();
            renderQuickResults();
        }
    });
}

function init() {
    document.body.dataset.arView = 'detect';

    document.getElementById('arErrorClose')?.addEventListener('click', hideArError);
    document.getElementById('arErrorConfirm')?.addEventListener('click', hideArError);
    arErrorModal?.addEventListener('click', event => {
        if (event.target === arErrorModal) hideArError();
    });

    window.addEventListener('resize', checkOrientation);
    window.addEventListener('orientationchange', checkOrientation);

    bindNavigation();
    bindSearch();
    bindTestButtons();
    bindPanelActions();
    bindRecognitionEvents();
    updateTargetWidget();
    renderHistory();
    updateProfile();
    showGuideIfNeeded();
}

window.addEventListener('beforeunload', () => {
    stopDetection();
    if (pendingStatusTimer) clearTimeout(pendingStatusTimer);
});

init();
