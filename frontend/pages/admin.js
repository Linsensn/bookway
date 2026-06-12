// Extracted from frontend/pages/admin.html
const ADMIN_API_BASE = '/api/v1/admin';
let categoryCache = [];

const searchTimeouts = {
    pending: null,
    official: null,
    category: null,
    user: null
};
const lastSearchKeys = {
    pending: null,
    official: null,
    category: null,
    user: null
};
let pendingRequestId = 0;
let officialRequestId = 0;
let categoryRequestId = 0;
let userRequestId = 0;

// 各模块排序变量
let officialSortField = 'id';
let officialSortOrder = 'asc';
let pendingSortField = 'id';
let pendingSortOrder = 'asc';
let categorySortField = 'id';
let categorySortOrder = 'asc';
let userSortField = 'id';
let userSortOrder = 'asc';

// 分页配置
const PAGE_SIZE_OPTIONS = [10, 20, 50, 100];
let pendingPage = 1;
let officialPage = 1;
let categoryPage = 1;
let userPage = 1;
let pendingPageSize = 10;
let officialPageSize = 10;
let categoryPageSize = 10;
let userPageSize = 10;
let pendingTotal = 0;
let officialTotal = 0;
let categoryTotal = 0;
let userTotal = 0;

function showElement(elementId) {
    document.getElementById(elementId).classList.remove('hidden');
}

function hideElement(elementId) {
    document.getElementById(elementId).classList.add('hidden');
}

function clearAdminAuth() {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('role');
    localStorage.removeItem('isLogin');
}

function showTip(id, text) {
    const el = document.getElementById(id);
    el.textContent = text;
    el.classList.remove('d-none');
}

function clearAllTips() {
    document.querySelectorAll('[id^="tip_"]').forEach(el => {
        el.classList.add('d-none');
        el.textContent = '';
    });
}

async function requestAdminApi(path, options = {}) {
    const token = localStorage.getItem('token');
    const headers = { ...(options.headers || {}) };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    if (options.body && typeof options.body === 'string' && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
    }

    const response = await fetch(`${ADMIN_API_BASE}${path}`, {
        ...options,
        headers
    });
    const data = await response.json().catch(() => null);

    if (response.status === 401) {
        clearAdminAuth();
        initAuthState();
        openAuthModal('login');
        throw new Error('登录已过期，请重新登录');
    }

    if (!response.ok || data?.success === false) {
        throw new Error(data?.message || data?.detail || '请求失败');
    }

    return data?.data ?? data;
}

function formatDateTime(value) {
    if (!value) return '-';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleString('zh-CN', { hour12: false });
}

function getAdminRoleText(role) {
    const roleMap = {
        admin: '超级管理员',
        manager: '管理员',
        qc: '质控人员'
    };
    return roleMap[role] || role || '-';
}

// 通用分页渲染控件
function renderPagination(containerId, currentPage, total, pageSize, pageSizeCallback, callbackFunc) {
    const box = document.getElementById(containerId);
    box.innerHTML = '';
    const totalPage = Math.ceil(total / pageSize);

    const paginationContainer = document.createElement('div');
    paginationContainer.className = 'pagination-container';

    // 显示总计数量
    const totalSpan = document.createElement('span');
    totalSpan.className = 'pagination-total';
    totalSpan.textContent = `Total ${total}`;
    paginationContainer.appendChild(totalSpan);

    // 每页条数选择
    const pageSizeSelect = document.createElement('select');
    pageSizeSelect.className = 'pagination-pagesize';
    PAGE_SIZE_OPTIONS.forEach(opt => {
        const option = document.createElement('option');
        option.value = opt;
        option.textContent = `${opt}/page`;
        if (opt === pageSize) option.selected = true;
        pageSizeSelect.appendChild(option);
    });
    pageSizeSelect.onchange = (e) => {
        const newSize = parseInt(e.target.value);
        pageSizeCallback(newSize);
    };
    paginationContainer.appendChild(pageSizeSelect);

    // 上一页按钮
    const prevBtn = document.createElement('button');
    prevBtn.textContent = '上一页';
    prevBtn.disabled = currentPage <= 1;
    prevBtn.className = 'btn btn-sm me-1';
    prevBtn.onclick = () => callbackFunc(currentPage - 1);
    paginationContainer.appendChild(prevBtn);

    // 页码按钮（最多显示10个页码）
    let startPage = Math.max(1, currentPage - 5);
    let endPage = Math.min(totalPage, startPage + 9);
    startPage = Math.max(1, endPage - 9);

    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.textContent = i;
        pageBtn.className = currentPage === i ? 'btn btn-sm btn-primary me-1' : 'btn btn-sm me-1';
        pageBtn.onclick = () => callbackFunc(i);
        paginationContainer.appendChild(pageBtn);
    }

    // 下一页按钮
    const nextBtn = document.createElement('button');
    nextBtn.textContent = '下一页';
    nextBtn.disabled = currentPage >= totalPage;
    nextBtn.className = 'btn btn-sm me-1';
    nextBtn.onclick = () => callbackFunc(currentPage + 1);
    paginationContainer.appendChild(nextBtn);

    // Go to 输入框
    const goToDiv = document.createElement('div');
    goToDiv.className = 'pagination-goto';
    goToDiv.innerHTML = `Go to <input type="number" min="1" max="${totalPage}" value="${currentPage}" class="goto-input">`;
    const gotoInput = goToDiv.querySelector('.goto-input');
    gotoInput.onkeydown = (e) => {
        if (e.key === 'Enter') {
            const targetPage = parseInt(gotoInput.value) || 1;
            const validPage = Math.max(1, Math.min(totalPage, targetPage));
            callbackFunc(validPage);
        }
    };
    paginationContainer.appendChild(goToDiv);

    // 当前页/总页数显示
    const pageInfo = document.createElement('span');
    pageInfo.className = 'pagination-info';
    pageInfo.textContent = `第 ${currentPage} / ${totalPage} 页`;
    paginationContainer.appendChild(pageInfo);

    box.appendChild(paginationContainer);
}

// ====================== 待审核书库 排序+分页 ======================
function sortPending(field) {
    if (pendingSortField === field) {
        pendingSortOrder = pendingSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        pendingSortField = field;
        pendingSortOrder = 'asc';
    }
    pendingPage = 1;
    renderPending(document.getElementById('pendingSearch').value.trim());
}

async function renderPending(keyword = '') {
    const tbody = document.getElementById('pendingTbody');
    const pageBox = document.getElementById('pendingPagination');
    tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">请先登录后查看待审核书库</td></tr>';
        return;
    }

    const currentRequestId = ++pendingRequestId;

    try {
        const params = new URLSearchParams({
            page: pendingPage.toString(),
            page_size: pendingPageSize.toString(),
            sort: pendingSortField,
            order: pendingSortOrder
        });
        const status = document.getElementById('pendingStatusFilter')?.value;
        if (status && status !== '') params.set('status', status);
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/pending-books?${params.toString()}`);
        if (currentRequestId !== pendingRequestId) return;

        pendingTotal = pageData.total || 0;
        const list = pageData.list || [];
        tbody.innerHTML = '';
        document.getElementById('pendingSelectAll').checked = false;

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">暂无待审核图书</td></tr>';
            return;
        }

        list.forEach(book => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
            <td><input type="checkbox" class="pending-select" value="${book.id}"></td>
            <td><img src="${book.cover_url}" width="50" onerror="this.src='https://via.placeholder.com/50'"></td>
            <td>${book.id}</td>
            <td>${book.title || ''}</td>
            <td>${book.author || ''}</td>
            <td>${book.publisher || ''}</td>
            <td>${book.status || '-'}</td>
            <td>${formatDateTime(book.created_at)}</td>
            <td>
                <button class="btn btn-sm btn-primary me-1" onclick="confirmToOfficial(${book.id})">通过</button>
                <button class="btn btn-sm btn-warning-custom me-1" onclick="rejectPendingBook(${book.id})">驳回</button>
                <button class="btn btn-sm btn-secondary me-1" onclick="openPendingBookModal(${book.id})">编辑</button>
                <button class="btn btn-sm btn-danger" onclick="deletePendingBook(${book.id})">删除</button>
            </td>`;
            tbody.appendChild(tr);
        });

        renderPagination('pendingPagination', pendingPage, pendingTotal, pendingPageSize, 
            (newSize) => { pendingPageSize = newSize; pendingPage = 1; renderPending(document.getElementById('pendingSearch').value.trim()); },
            (newPage) => { pendingPage = newPage; renderPending(document.getElementById('pendingSearch').value.trim()); }
        );
    } catch (error) {
        if (currentRequestId === pendingRequestId) {
            tbody.innerHTML = `<tr><td colspan="9" class="text-center text-danger py-4">${error.message || '待审核书库加载失败'}</td></tr>`;
        }
    }
}

async function renderPendingStats() {
    const statsBox = document.getElementById('pendingStatsBox');
    if (!statsBox || !localStorage.getItem('token')) return;
    try {
        const stats = await requestAdminApi('/pending-books/stats');
        statsBox.textContent = `待审核：${stats.pending} / 已通过：${stats.approved} / 已驳回：${stats.rejected} / 总计：${stats.total}`;
    } catch (error) {
        statsBox.textContent = '待审核统计加载失败';
    }
}

// ====================== 正式书库 排序+分页 ======================
function sortOfficial(field) {
    if (officialSortField === field) {
        officialSortOrder = officialSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        officialSortField = field;
        officialSortOrder = 'asc';
    }
    officialPage = 1;
    renderOfficial(document.getElementById('officialSearch').value.trim());
}

async function renderOfficial(keyword = '') {
    const tbody = document.getElementById('officialTbody');
    const pageBox = document.getElementById('officialPagination');
    tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">请先登录后查看正式书库</td></tr>';
        return;
    }

    const currentRequestId = ++officialRequestId;

    try {
        const params = new URLSearchParams({
            page: officialPage.toString(),
            page_size: officialPageSize.toString(),
            sort: officialSortField,
            order: officialSortOrder
        });
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/books?${params.toString()}`);
        if (currentRequestId !== officialRequestId) return;

        officialTotal = pageData.total || 0;
        const list = pageData.list || [];
        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">暂无正式书籍数据</td></tr>';
            return;
        }

        list.forEach(book => {
            const cover = book?.cover_url || 'https://via.placeholder.com/50';
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><img src="${cover}" width="50" onerror="this.src='https://via.placeholder.com/50'"></td>
                <td>${book.id || '-'}</td>
                <td>${book.title || ''}</td>
                <td>${book.author || ''}</td>
                <td>${book.publisher || ''}</td>
                <td>${book.stock ?? 0}</td>
                <td>${formatDateTime(book.created_at)}</td>
                <td>
                    <button class="btn btn-sm btn-info me-1" onclick="openBookDetail(${book.id})">详情</button>
                    <button class="btn btn-sm btn-warning-custom me-1" onclick="openEditBook(${book.id})">编辑</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteBook(${book.id})">删除</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        renderPagination('officialPagination', officialPage, officialTotal, officialPageSize, 
            (newSize) => { officialPageSize = newSize; officialPage = 1; renderOfficial(document.getElementById('officialSearch').value.trim()); },
            (newPage) => { officialPage = newPage; renderOfficial(document.getElementById('officialSearch').value.trim()); }
        );
    } catch (error) {
        if (currentRequestId === officialRequestId) {
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4">${error.message || '正式书库加载失败'}</td></tr>`;
        }
    }
}

async function openBookDetail(id) {
    try {
        const book = await requestAdminApi(`/books/${id}`);
        document.getElementById('detailId').textContent = book.id;
        document.getElementById('detailTitle').textContent = book.title;
        document.getElementById('detailAuthor').textContent = book.author;
        document.getElementById('detailIsbn').textContent = book.isbn;
        document.getElementById('detailPublisher').textContent = book.publisher || '-';
        document.getElementById('detailPublishDate').textContent = book.publish_date || '-';
        document.getElementById('detailStock').textContent = book.stock || 0;
        document.getElementById('detailSummary').textContent = book.summary || '无简介';
        document.getElementById('detailCover').src = book.cover_url || 'https://via.placeholder.com/200';
        showElement('bookDetailModal');
    } catch (e) {
        alert(e.message);
    }
}

// ====================== 分类管理 排序+分页 ======================
function sortCategory(field) {
    if (categorySortField === field) {
        categorySortOrder = categorySortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        categorySortField = field;
        categorySortOrder = 'asc';
    }
    categoryPage = 1;
    renderCategory();
}

async function renderCategory() {
    const tbody = document.getElementById('categoryTbody');
    const pageBox = document.getElementById('categoryPagination');
    tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">请先登录后查看分类列表</td></tr>';
        return;
    }

    const currentRequestId = ++categoryRequestId;
    try {
        const params = new URLSearchParams({
            page: categoryPage.toString(),
            page_size: categoryPageSize.toString(),
            sort: categorySortField,
            order: categorySortOrder
        });
        const pageData = await requestAdminApi(`/categories?${params.toString()}`);
        if (currentRequestId !== categoryRequestId) return;

        categoryTotal = pageData.total || 0;
        const list = pageData.list || [];
        categoryCache = list;
        tbody.innerHTML = '';
        document.getElementById('categorySelectAll').checked = false;

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">暂无分类</td></tr>';
            return;
        }

        list.forEach(cat => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><input type="checkbox" class="category-select" value="${cat.id}"></td>
                <td>${cat.id}</td>
                <td>${cat.name || ''}</td>
                <td>${formatDateTime(cat.created_at)}</td>
                <td>${formatDateTime(cat.updated_at)}</td>
                <td>
                    <button class="btn btn-sm btn-warning-custom me-1" onclick="openCategoryModal(${cat.id})">编辑</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteCategory(${cat.id})">删除</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        renderPagination('categoryPagination', categoryPage, categoryTotal, categoryPageSize, 
            (newSize) => { categoryPageSize = newSize; categoryPage = 1; renderCategory(); },
            (newPage) => { categoryPage = newPage; renderCategory(); }
        );
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-4">${error.message || '分类列表加载失败'}</td></tr>`;
    }
}

// ====================== 用户权限 排序+分页 ======================
function sortUser(field) {
    if (userSortField === field) {
        userSortOrder = userSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        userSortField = field;
        userSortOrder = 'asc';
    }
    userPage = 1;
    renderUser();
}

async function renderUser() {
    const tbody = document.getElementById('userTbody');
    const pageBox = document.getElementById('userPagination');
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">请先登录后查看管理员列表</td></tr>';
        return;
    }

    const currentRequestId = ++userRequestId;
    try {
        const params = new URLSearchParams({
            page: userPage.toString(),
            page_size: userPageSize.toString(),
            sort: userSortField,
            order: userSortOrder
        });
        const pageData = await requestAdminApi(`/list?${params.toString()}`);
        if (currentRequestId !== userRequestId) return;

        userTotal = pageData.total || 0;
        const list = pageData.list || [];
        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">暂无管理员数据</td></tr>';
            return;
        }

        list.forEach(admin => {
            const tr = document.createElement('tr');
            const displayName = admin.nickname ? `${admin.username} (${admin.nickname})` : admin.username;
            const statusText = admin.is_active ? '' : ' / 已停用';
            const statusAction = admin.is_active
                ? `<button class="btn btn-sm btn-danger" onclick="deleteAdminUser(${admin.id})">删除</button>`
                : `<button class="btn btn-sm btn-success" onclick="restoreAdminUser(${admin.id})">恢复</button>`;

            tr.innerHTML = `
                <td>${admin.id}</td>
                <td>${displayName}</td>
                <td>${getAdminRoleText(admin.role)}${statusText}</td>
                <td>${formatDateTime(admin.created_at)}</td>
                <td>
                    <button class="btn btn-sm btn-warning-custom me-1" onclick="openEditUser(${admin.id})">编辑权限</button>
                    ${statusAction}
                </td>
            `;
            tbody.appendChild(tr);
        });

        renderPagination('userPagination', userPage, userTotal, userPageSize, 
            (newSize) => { userPageSize = newSize; userPage = 1; renderUser(); },
            (newPage) => { userPage = newPage; renderUser(); }
        );
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-4">${error.message || '管理员列表加载失败'}</td></tr>`;
    }
}

// 搜索逻辑（搜索重置到第一页）
function getBookSearchKey(type) {
    if (type === 'pending') {
        const keyword = document.getElementById('pendingSearch').value.trim();
        const status = document.getElementById('pendingStatusFilter')?.value || '';
        return `${status}|${keyword}`;
    }
    if (type === 'official') return document.getElementById('officialSearch').value.trim();
    return '';
}

function runBookSearch(type) {
    const searchKey = getBookSearchKey(type);
    if (lastSearchKeys[type] === searchKey) return;
    lastSearchKeys[type] = searchKey;

    if (type === 'pending') {
        pendingPage = 1;
        renderPending(document.getElementById('pendingSearch').value.trim());
    } else if (type === 'official') {
        officialPage = 1;
        renderOfficial(document.getElementById('officialSearch').value.trim());
    }
}

function searchBooks(type, immediate = false) {
    clearTimeout(searchTimeouts[type]);
    if (immediate) {
        runBookSearch(type);
        return;
    }
    searchTimeouts[type] = setTimeout(() => runBookSearch(type), 400);
}

// 待审核操作函数
async function confirmToOfficial(id) {
    try {
        await requestAdminApi(`/pending-books/${id}/review`, {
            method: 'POST',
            body: JSON.stringify({ action: 'approve' })
        });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('已成功入库正式书库');
    } catch (error) {
        alert(error.message || '审核通过失败');
    }
}

async function rejectPendingBook(id) {
    const rejectedReason = prompt('请输入驳回原因');
    if (!rejectedReason) return;
    try {
        await requestAdminApi(`/pending-books/${id}/review`, {
            method: 'POST',
            body: JSON.stringify({ action: 'reject', rejected_reason: rejectedReason })
        });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        alert('已驳回待审核图书');
    } catch (error) {
        alert(error.message || '驳回失败');
    }
}

async function deletePendingBook(id) {
    if (!confirm('确定要删除该待审核图书吗？')) return;
    try {
        await requestAdminApi(`/pending-books/${id}`, { method: 'DELETE' });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        alert('待审核图书删除成功');
    } catch (error) {
        alert(error.message || '待审核图书删除失败');
    }
}

function resetPendingBookForm() {
    document.getElementById('pendingBookId').value = '';
    document.getElementById('pendingBookTitle').value = '';
    document.getElementById('pendingBookAuthor').value = '';
    document.getElementById('pendingBookIsbn').value = '';
    document.getElementById('pendingBookPublisher').value = '';
    document.getElementById('pendingBookPublishDate').value = '';
    document.getElementById('pendingBookCategoryId').value = '';
    document.getElementById('pendingBookSearchKeyword').value = '';
    document.getElementById('pendingBookDeviceId').value = '';
    document.getElementById('pendingBookSummary').value = '';
}

async function openPendingBookModal(id = null) {
    clearAllTips();
    resetPendingBookForm();
    document.getElementById('pendingBookModalTitle').textContent = id ? '编辑待审核图书' : '新增待审核图书';
    if (id) {
        try {
            const book = await requestAdminApi(`/pending-books/${id}`);
            document.getElementById('pendingBookId').value = book.id;
            document.getElementById('pendingBookTitle').value = book.title || '';
            document.getElementById('pendingBookAuthor').value = book.author || '';
            document.getElementById('pendingBookIsbn').value = book.isbn || '';
            document.getElementById('pendingBookPublisher').value = book.publisher || '';
            document.getElementById('pendingBookPublishDate').value = book.publish_date || '';
            document.getElementById('pendingBookCategoryId').value = book.category_id || book.category || '';
            document.getElementById('pendingBookSearchKeyword').value = book.search_keyword || '';
            document.getElementById('pendingBookDeviceId').value = book.device_id || '';
            document.getElementById('pendingBookSummary').value = book.summary || '';
        } catch (error) {
            alert(error.message || '待审核图书详情获取失败');
            return;
        }
    }
    showElement('pendingBookModal');
}

async function savePendingBook() {
    clearAllTips();
    const id = document.getElementById('pendingBookId').value;
    const title = document.getElementById('pendingBookTitle').value.trim();
    const author = document.getElementById('pendingBookAuthor').value.trim();
    const isbn = document.getElementById('pendingBookIsbn').value.trim();
    const coverFile = document.getElementById('pendingBookCoverFile').files[0];
    let hasError = false;
    if (!title) { showTip('tip_pendingBookTitle', '请填写图书名称'); hasError = true; }
    if (!author) { showTip('tip_pendingBookAuthor', '请填写作者'); hasError = true; }
    if (!isbn) { showTip('tip_pendingBookIsbn', '请填写ISBN'); hasError = true; }
    if (!coverFile && !id) { showTip('tip_pendingBookCoverFile', '请上传封面图片'); hasError = true; }
    if (hasError) return;

    const formData = new FormData();
    formData.append('title', title);
    formData.append('author', author);
    formData.append('isbn', isbn);
    formData.append('publisher', document.getElementById('pendingBookPublisher').value.trim());
    formData.append('publish_date', document.getElementById('pendingBookPublishDate').value);
    formData.append('category_id', document.getElementById('pendingBookCategoryId').value.trim());
    formData.append('search_keyword', document.getElementById('pendingBookSearchKeyword').value.trim());
    formData.append('summary', document.getElementById('pendingBookSummary').value.trim());
    if (coverFile) formData.append('cover_file', coverFile);

    try {
        await requestAdminApi(id ? `/pending-books/${id}` : '/pending-books', {
            method: id ? 'PUT' : 'POST',
            body: formData,
            headers: {}
        });
        hideElement('pendingBookModal');
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        alert(id ? '待审核图书更新成功' : '待审核图书添加成功');
    } catch (error) {
        alert(error.message || '待审核图书保存失败');
    }
}

function getSelectedPendingIds() {
    return Array.from(document.querySelectorAll('.pending-select:checked')).map(item => Number(item.value));
}

function togglePendingSelectAll(checked) {
    document.querySelectorAll('.pending-select').forEach(item => item.checked = checked);
}

async function batchDeletePending() {
    const ids = getSelectedPendingIds();
    if (ids.length === 0) { alert('请先选择待审核图书'); return; }
    if (!confirm(`确定要批量删除 ${ids.length} 条待审核图书吗？`)) return;
    try {
        await requestAdminApi('/pending-books/batch', { method: 'DELETE', body: JSON.stringify({ ids }) });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        alert('批量删除完成');
    } catch (error) { alert(error.message || '批量删除失败'); }
}

async function batchReviewPending(action) {
    const ids = getSelectedPendingIds();
    if (ids.length === 0) { alert('请先选择待审核图书'); return; }
    const payload = { ids, action };
    if (action === 'reject') {
        const rejectedReason = prompt('请输入批量驳回原因');
        if (!rejectedReason) return;
        payload.rejected_reason = rejectedReason;
    } else { payload.rejected_reason = null; }
    try {
        await requestAdminApi('/pending-books/batch/review', { method: 'POST', body: JSON.stringify(payload) });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        if (action === 'approve') await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('批量审核完成');
    } catch (error) { alert(error.message || '批量审核失败'); }
}

// 正式图书编辑删除
async function openEditBook(id) {
    clearAllTips();
    try {
        const book = await requestAdminApi(`/books/${id}`);
        document.getElementById('editBookId').value = book.id;
        document.getElementById('editBookName').value = book.title || '';
        document.getElementById('editBookAuthor').value = book.author || '';
        document.getElementById('editBookIsbn').value = book.isbn || '';
        document.getElementById('editBookPublisher').value = book.publisher || '';
        document.getElementById('editBookStock').value = book.stock || 0;
        showElement('editBookModal');
    } catch (error) { alert(error.message || '图书详情获取失败'); }
}

async function saveEditBook() {
    clearAllTips();
    const id = Number(document.getElementById('editBookId').value);
    const name = document.getElementById('editBookName').value.trim();
    const author = document.getElementById('editBookAuthor').value.trim();
    const isbn = document.getElementById('editBookIsbn').value.trim();
    const stock = document.getElementById('editBookStock').value.trim();
    let hasError = false;
    if (!name) { showTip('tip_editBookName', '请填写图书名称'); hasError = true; }
    if (!author) { showTip('tip_editBookAuthor', '请填写作者'); hasError = true; }
    if (!isbn) { showTip('tip_editBookIsbn', '请填写ISBN'); hasError = true; }
    if (!stock) { showTip('tip_editBookStock', '请填写库存数量'); hasError = true; }
    if (hasError) return;
    try {
        await requestAdminApi(`/books/${id}`, {
            method: 'PUT',
            body: JSON.stringify({
                title: name, author, isbn: isbn || null,
                publisher: document.getElementById('editBookPublisher').value.trim() || null,
                stock: Number(stock)
            })
        });
        hideElement('editBookModal');
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书信息修改成功');
    } catch (error) { alert(error.message || '图书信息修改失败'); }
}

async function deleteBook(id) {
    if (!confirm('确定要删除该图书吗？此操作不可恢复！')) return;
    try {
        await requestAdminApi(`/books/${id}`, { method: 'DELETE' });
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书删除成功');
    } catch (error) { alert(error.message || '图书删除失败'); }
}

function openCreateBookModal() {
    clearAllTips();
    document.getElementById('createBookTitle').value = '';
    document.getElementById('createBookAuthor').value = '';
    document.getElementById('createBookIsbn').value = '';
    document.getElementById('createBookPublisher').value = '';
    document.getElementById('createBookPublishDate').value = '';
    document.getElementById('createBookStock').value = '0';
    document.getElementById('createBookSummary').value = '';
    showElement('createBookModal');
}

async function saveCreateBook() {
    clearAllTips();
    const title = document.getElementById('createBookTitle').value.trim();
    const author = document.getElementById('createBookAuthor').value.trim();
    const isbn = document.getElementById('createBookIsbn').value.trim();
    const stock = document.getElementById('createBookStock').value.trim();
    const coverFile = document.getElementById('createBookCoverFile').files[0];
    let hasError = false;
    if (!title) { showTip('tip_createBookTitle', '请填写图书名称'); hasError = true; }
    if (!author) { showTip('tip_createBookAuthor', '请填写作者'); hasError = true; }
    if (!isbn) { showTip('tip_createBookIsbn', '请填写ISBN'); hasError = true; }
    if (!stock) { showTip('tip_createBookStock', '请填写库存'); hasError = true; }
    if (!coverFile) { showTip('tip_createBookCoverFile', '请上传封面图片'); hasError = true; }
    if (hasError) return;
    const formData = new FormData();
    formData.append('title', title);
    formData.append('author', author);
    formData.append('isbn', isbn);
    formData.append('stock', stock);
    formData.append('publisher', document.getElementById('createBookPublisher').value.trim());
    formData.append('publish_date', document.getElementById('createBookPublishDate').value);
    formData.append('summary', document.getElementById('createBookSummary').value.trim());
    formData.append('cover_file', coverFile);
    try {
        await requestAdminApi('/books', { method: 'POST', body: formData, headers: {} });
        hideElement('createBookModal');
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书创建成功');
    } catch (err) { alert(err.message); }
}

// 分类操作
function openCategoryModal(id = '') {
    clearAllTips();
    const category = id ? categoryCache.find(item => item.id === id) : null;
    document.getElementById('categoryId').value = id || '';
    document.getElementById('categoryName').value = category?.name || '';
    document.getElementById('categoryModalTitle').textContent = id ? '编辑分类' : '新增分类';
    showElement('categoryModal');
}

async function saveCategory() {
    clearAllTips();
    const id = document.getElementById('categoryId').value;
    const name = document.getElementById('categoryName').value.trim();
    if (!name) { showTip('tip_categoryName', '请填写分类名称'); return; }
    try {
        await requestAdminApi(id ? `/categories/${id}` : '/categories', {
            method: id ? 'PUT' : 'POST',
            body: JSON.stringify({ name })
        });
        hideElement('categoryModal');
        await renderCategory();
        alert(id ? '分类修改成功' : '分类新增成功');
    } catch (error) { alert(error.message || '分类保存失败'); }
}

async function deleteCategory(id) {
    if (!confirm('确定要删除该分类吗？已绑定书籍的分类可能无法删除。')) return;
    try {
        await requestAdminApi(`/categories/${id}`, { method: 'DELETE' });
        await renderCategory();
        alert('分类删除成功');
    } catch (error) { alert(error.message || '分类删除失败'); }
}

function getSelectedCategoryIds() {
    return Array.from(document.querySelectorAll('.category-select:checked')).map(item => Number(item.value));
}

function toggleCategorySelectAll(checked) {
    document.querySelectorAll('.category-select').forEach(item => item.checked = checked);
}

async function batchCreateCategories() {
    const input = prompt('请输入要新增的分类名称，多个分类用逗号或换行分隔');
    if (!input) return;
    const names = input.split(/[\n,，]/).map(item => item.trim()).filter(Boolean);
    if (names.length === 0) { alert('请至少输入一个分类名称'); return; }
    try {
        await requestAdminApi('/categories/batch', { method: 'POST', body: JSON.stringify({ names }) });
        await renderCategory();
        alert('批量新增分类成功');
    } catch (error) { alert(error.message || '批量新增分类失败'); }
}

async function batchDeleteCategories() {
    const ids = getSelectedCategoryIds();
    if (ids.length === 0) { alert('请先勾选要删除的分类'); return; }
    if (!confirm(`确定要删除选中的 ${ids.length} 个分类吗？已绑定书籍的分类会由后端保护。`)) return;
    try {
        await requestAdminApi('/categories/batch', { method: 'DELETE', body: JSON.stringify({ ids }) });
        await renderCategory();
        alert('批量删除分类完成');
    } catch (error) { alert(error.message || '批量删除分类失败'); }
}

// 用户权限操作
async function openEditUser(id) {
    try {
        const user = await requestAdminApi(`/${id}`);
        document.getElementById('editUserId').value = user.id;
        document.getElementById('editUserName').value = user.username;
        document.getElementById('editUserRole').value = user.role;
        showElement('editUserModal');
    } catch (error) { alert(error.message || '管理员详情获取失败'); }
}

async function saveEditUser() {
    const id = Number(document.getElementById('editUserId').value);
    const role = document.getElementById('editUserRole').value;
    try {
        await requestAdminApi(`/${id}`, { method: 'PUT', body: JSON.stringify({ role }) });
        hideElement('editUserModal');
        await renderUser();
        alert('用户权限修改成功');
    } catch (error) { alert(error.message || '用户权限修改失败'); }
}

async function deleteAdminUser(id) {
    if (!confirm('确定要删除该管理员吗？')) return;
    try {
        await requestAdminApi(`/${id}`, { method: 'DELETE' });
        await renderUser();
        alert('管理员删除成功');
    } catch (error) { alert(error.message || '管理员删除失败'); }
}

async function restoreAdminUser(id) {
    try {
        await requestAdminApi(`/${id}/restore`, { method: 'POST' });
        await renderUser();
        alert('管理员恢复成功');
    } catch (error) { alert(error.message || '管理员恢复失败'); }
}

// 页面初始化
window.onload = function () {
    renderPending();
    renderPendingStats();
    renderOfficial();
    renderCategory();
    renderUser();
    initAuthState();
};

function initAuthState() {
    const token = localStorage.getItem('token');
    const username = localStorage.getItem('username') || '管理员';
    if (token) {
        hideElement('unloginState');
        showElement('loginState');
        document.getElementById('currentUsername').textContent = username;
    } else {
        showElement('unloginState');
        hideElement('loginState');
    }
}

function openAuthModal(type) {
    showElement('authModal');
    switchModal(type);
}

function switchModal(type) {
    clearAllTips();
    if (type === 'login') {
        showElement('loginBox');
        hideElement('registerBox');
    } else {
        hideElement('loginBox');
        showElement('registerBox');
    }
}

async function handleLogin() {
    clearAllTips();
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value.trim();
    if (!username) { showTip('tip_loginUsername', '请输入账号'); return; }
    if (!password) { showTip('tip_loginPassword', '请输入密码'); return; }
    const body = new URLSearchParams();
    body.append('username', username);
    body.append('password', password);
    body.append('grant_type', 'password');
    body.append('scope', '');
    try {
        const data = await requestAdminApi('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body
        });
        localStorage.setItem('token', data.access_token);
        localStorage.setItem('username', data.nickname || username);
        localStorage.setItem('role', data.role || '');
        initAuthState();
        hideElement('authModal');
        renderPending(); renderPendingStats(); renderOfficial(); renderCategory(); renderUser();
        alert('登录成功');
    } catch (error) { alert(error.message || '账号或密码错误'); }
}

async function handleRegister() {
    clearAllTips();
    const username = document.getElementById('regUsername').value.trim();
    const pwd = document.getElementById('regPassword').value.trim();
    const cpwd = document.getElementById('regConfirmPwd').value.trim();
    if (!localStorage.getItem('token')) {
        alert('请先登录管理员账号后再创建管理员');
        switchModal('login');
        return;
    }
    let hasErr = false;
    if (!username) { showTip('tip_regUsername', '请填写账号'); hasErr = true; }
    if (!pwd) { showTip('tip_regPassword', '请填写密码'); hasErr = true; }
    if (pwd !== cpwd) { showTip('tip_regConfirmPwd', '两次密码不一致'); hasErr = true; }
    if (hasErr) return;
    try {
        await requestAdminApi('/', {
            method: 'POST',
            body: JSON.stringify({ username, password: pwd, nickname: username, role: 'manager' })
        });
        await renderUser();
        alert('管理员创建成功');
        hideElement('authModal');
    } catch (error) { alert(error.message || '管理员创建失败'); }
}

async function handleLogout() {
    try {
        if (localStorage.getItem('token')) await requestAdminApi('/logout', { method: 'POST' });
    } catch (error) {
        console.warn('Logout request failed:', error);
    } finally {
        clearAdminAuth();
        initAuthState();
        renderPending(); renderOfficial(); renderCategory(); renderUser();
        alert('已退出登录');
    }
}

// 侧边栏点击切换
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => {
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        const target = item.dataset.target;
        document.querySelectorAll('.content-module').forEach(m => m.classList.remove('active'));
        document.getElementById(target).classList.add('active');
    });
});

// 点击遮罩关闭弹窗
document.querySelectorAll('.modal-overlay').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) hideElement(modal.id);
    });
});