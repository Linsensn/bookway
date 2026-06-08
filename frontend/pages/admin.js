// Extracted from frontend/pages/admin.html
const ADMIN_API_BASE = '/api/v1/admin';
let categoryCache = [];

const searchTimeouts = {
    pending: null,
    official: null
};
const lastSearchKeys = {
    pending: null,
    official: null
};
let pendingRequestId = 0;
let officialRequestId = 0;

// 新增：排序全局变量
let officialSortField = 'id';
let officialSortOrder = 'asc';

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

// 新增：表单错误提示工具方法
function showTip(id, text) {
    const el = document.getElementById(id);
    el.textContent = text;
    el.classList.remove('d-none');
}
// 新增：清空所有表单提示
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

// 渲染待确认书库
async function renderPending(keyword = '') {
    // 表格列数由8改为9（新增封面列）
    const tbody = document.getElementById('pendingTbody');
    tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">加载中...</td></tr>';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">请先登录后查看待审核书库</td></tr>';
        return;
    }

    const currentRequestId = ++pendingRequestId;

    try {
        const params = new URLSearchParams({
            page: '1',
            page_size: '20'
        });
        // 修复：只在status有值时才拼接参数，解决统计和列表数量不一致
        const status = document.getElementById('pendingStatusFilter')?.value;
        if (status && status !== '') params.set('status', status);
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/pending-books?${params.toString()}`);

        if (currentRequestId !== pendingRequestId) return;

        const list = pageData.list || [];
        tbody.innerHTML = '';
        document.getElementById('pendingSelectAll').checked = false;

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">暂无待审核图书</td></tr>';
            return;
        }

        list.forEach(book => {
        const tr = document.createElement('tr');
        // 新增封面单元格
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
            </td>
        `;
        tbody.appendChild(tr);
    });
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

// 渲染正式书库
async function renderOfficial(keyword = '') {
    // 列数7改为8（封面+排序表头）
    const tbody = document.getElementById('officialTbody');
    tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">加载中...</td></tr>';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">请先登录后查看正式书库</td></tr>';
        return;
    }

    const currentRequestId = ++officialRequestId;

    try {
        const params = new URLSearchParams({
            page: '1',
            page_size: '20'
        });
        if (keyword) params.set('keyword', keyword);
        // 拼接排序参数
        params.set('sort', officialSortField);
        params.set('order', officialSortOrder);

        const pageData = await requestAdminApi(`/books?${params.toString()}`);

        if (currentRequestId !== officialRequestId) return;

        const list = pageData.list || [];
        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-4">暂无正式书籍数据</td></tr>';
            return;
        }

        list.forEach(book => {
        const tr = document.createElement('tr');
        // 封面、库存、详情按钮
        tr.innerHTML = `
            <td><img src="${book.cover_url}" width="50" onerror="this.src='https://via.placeholder.com/50'"></td>
            <td>${book.id}</td>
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
    } catch (error) {
        if (currentRequestId === officialRequestId) {
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-4">${error.message || '正式书库加载失败'}</td></tr>`;
        }
    }
}

// 新增：排序切换函数
function sortOfficial(field) {
    if (officialSortField === field) {
        officialSortOrder = officialSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        officialSortField = field;
        officialSortOrder = 'asc';
    }
    renderOfficial(document.getElementById('officialSearch').value.trim());
}

// 新增：打开图书二级详情弹窗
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

// 渲染图书分类管理
async function renderCategory() {
    const tbody = document.getElementById('categoryTbody');
    tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">加载中...</td></tr>';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">请先登录后查看分类列表</td></tr>';
        return;
    }

    try {
        const pageData = await requestAdminApi('/categories?page=1&page_size=20');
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
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-4">${error.message || '分类列表加载失败'}</td></tr>`;
    }
}

// 渲染用户权限管理
async function renderUser() {
    const tbody = document.getElementById('userTbody');
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">加载中...</td></tr>';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">请先登录后查看管理员列表</td></tr>';
        return;
    }

    try {
        const pageData = await requestAdminApi('/list?page=1&page_size=20');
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
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-4">${error.message || '管理员列表加载失败'}</td></tr>`;
    }
}

function getBookSearchKey(type) {
    if (type === 'pending') {
        const keyword = document.getElementById('pendingSearch').value.trim();
        const status = document.getElementById('pendingStatusFilter')?.value || '';
        return `${status}|${keyword}`;
    }

    if (type === 'official') {
        return document.getElementById('officialSearch').value.trim();
    }

    return '';
}

function runBookSearch(type) {
    const searchKey = getBookSearchKey(type);
    if (lastSearchKeys[type] === searchKey) return;
    lastSearchKeys[type] = searchKey;

    if (type === 'pending') {
        renderPending(document.getElementById('pendingSearch').value.trim());
    } else if (type === 'official') {
        renderOfficial(document.getElementById('officialSearch').value.trim());
    }
}

// Debounced book search. Pass immediate=true for select change/blur.
function searchBooks(type, immediate = false) {
    clearTimeout(searchTimeouts[type]);

    if (immediate) {
        runBookSearch(type);
        return;
    }

    searchTimeouts[type] = setTimeout(() => runBookSearch(type), 400);
}

// 图书确认入库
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
            body: JSON.stringify({
                action: 'reject',
                rejected_reason: rejectedReason
            })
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
    // 新增才强制上传封面，编辑可留空
    if (!coverFile && !id) { showTip('tip_pendingBookCoverFile', '请上传封面图片'); hasError = true; }
    if (hasError) return;

    // 改用FormData传输文件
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
            headers: {} // FormData自动携带content-type，禁止手动覆盖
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
    document.querySelectorAll('.pending-select').forEach(item => {
        item.checked = checked;
    });
}

async function batchDeletePending() {
    const ids = getSelectedPendingIds();
    if (ids.length === 0) {
        alert('请先选择待审核图书');
        return;
    }
    if (!confirm(`确定要批量删除 ${ids.length} 条待审核图书吗？`)) return;

    try {
        await requestAdminApi('/pending-books/batch', {
            method: 'DELETE',
            body: JSON.stringify({ ids })
        });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        alert('批量删除完成');
    } catch (error) {
        alert(error.message || '批量删除失败');
    }
}

async function batchReviewPending(action) {
    const ids = getSelectedPendingIds();
    if (ids.length === 0) {
        alert('请先选择待审核图书');
        return;
    }

    const payload = { ids, action };
    if (action === 'reject') {
        const rejectedReason = prompt('请输入批量驳回原因');
        if (!rejectedReason) return;
        payload.rejected_reason = rejectedReason;
    } else {
        payload.rejected_reason = null;
    }

    try {
        await requestAdminApi('/pending-books/batch/review', {
            method: 'POST',
            body: JSON.stringify(payload)
        });
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        if (action === 'approve') {
            await renderOfficial(document.getElementById('officialSearch').value.trim());
        }
        alert('批量审核完成');
    } catch (error) {
        alert(error.message || '批量审核失败');
    }
}

// 打开编辑图书弹窗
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
    } catch (error) {
        alert(error.message || '图书详情获取失败');
    }
}

// 保存编辑图书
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
                title: name,
                author,
                isbn: isbn || null,
                publisher: document.getElementById('editBookPublisher').value.trim() || null,
                stock: Number(stock)
            })
        });

        hideElement('editBookModal');
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书信息修改成功');
    } catch (error) {
        alert(error.message || '图书信息修改失败');
    }
}

// 删除图书
async function deleteBook(id) {
    if (!confirm('确定要删除该图书吗？此操作不可恢复！')) return;

    try {
        await requestAdminApi(`/books/${id}`, { method: 'DELETE' });
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书删除成功');
    } catch (error) {
        alert(error.message || '图书删除失败');
    }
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
        await requestAdminApi('/books', {
            method: 'POST',
            body: formData,
            headers: {}
        });

        hideElement('createBookModal');
        await renderOfficial(document.getElementById('officialSearch').value.trim());
        alert('图书创建成功');
    } catch (err) {
        alert(err.message);
    }
}

// 打开新增/编辑分类弹窗
function openCategoryModal(id = '') {
    clearAllTips();
    const category = id ? categoryCache.find(item => item.id === id) : null;
    document.getElementById('categoryId').value = id || '';
    document.getElementById('categoryName').value = category?.name || '';
    document.getElementById('categoryModalTitle').textContent = id ? '编辑分类' : '新增分类';
    showElement('categoryModal');
}

// 保存分类
async function saveCategory() {
    clearAllTips();
    const id = document.getElementById('categoryId').value;
    const name = document.getElementById('categoryName').value.trim();

    if (!name) {
        showTip('tip_categoryName', '请填写分类名称');
        return;
    }

    try {
        await requestAdminApi(id ? `/categories/${id}` : '/categories', {
            method: id ? 'PUT' : 'POST',
            body: JSON.stringify({ name })
        });

        hideElement('categoryModal');
        await renderCategory();
        alert(id ? '分类修改成功' : '分类新增成功');
    } catch (error) {
        alert(error.message || '分类保存失败');
    }
}

async function deleteCategory(id) {
    if (!confirm('确定要删除该分类吗？已绑定书籍的分类可能无法删除。')) return;

    try {
        await requestAdminApi(`/categories/${id}`, { method: 'DELETE' });
        await renderCategory();
        alert('分类删除成功');
    } catch (error) {
        alert(error.message || '分类删除失败');
    }
}

function getSelectedCategoryIds() {
    return Array.from(document.querySelectorAll('.category-select:checked')).map(item => Number(item.value));
}

function toggleCategorySelectAll(checked) {
    document.querySelectorAll('.category-select').forEach(item => {
        item.checked = checked;
    });
}

async function batchCreateCategories() {
    const input = prompt('请输入要新增的分类名称，多个分类用逗号或换行分隔');
    if (!input) return;

    const names = input
        .split(/[\n,，]/)
        .map(item => item.trim())
        .filter(Boolean);

    if (names.length === 0) {
        alert('请至少输入一个分类名称');
        return;
    }

    try {
        await requestAdminApi('/categories/batch', {
            method: 'POST',
            body: JSON.stringify({ names })
        });
        await renderCategory();
        alert('批量新增分类成功');
    } catch (error) {
        alert(error.message || '批量新增分类失败');
    }
}

async function batchDeleteCategories() {
    const ids = getSelectedCategoryIds();
    if (ids.length === 0) {
        alert('请先勾选要删除的分类');
        return;
    }

    if (!confirm(`确定要删除选中的 ${ids.length} 个分类吗？已绑定书籍的分类会由后端保护。`)) return;

    try {
        await requestAdminApi('/categories/batch', {
            method: 'DELETE',
            body: JSON.stringify({ ids })
        });
        await renderCategory();
        alert('批量删除分类完成');
    } catch (error) {
        alert(error.message || '批量删除分类失败');
    }
}

// 打开编辑用户弹窗
async function openEditUser(id) {
    try {
        const user = await requestAdminApi(`/${id}`);
        document.getElementById('editUserId').value = user.id;
        document.getElementById('editUserName').value = user.username;
        document.getElementById('editUserRole').value = user.role;
        showElement('editUserModal');
    } catch (error) {
        alert(error.message || '管理员详情获取失败');
    }
}

// 保存编辑用户
async function saveEditUser() {
    const id = Number(document.getElementById('editUserId').value);
    const role = document.getElementById('editUserRole').value;

    try {
        await requestAdminApi(`/${id}`, {
            method: 'PUT',
            body: JSON.stringify({ role })
        });

        hideElement('editUserModal');
        await renderUser();
        alert('用户权限修改成功');
    } catch (error) {
        alert(error.message || '用户权限修改失败');
    }
}

async function deleteAdminUser(id) {
    if (!confirm('确定要删除该管理员吗？')) return;

    try {
        await requestAdminApi(`/${id}`, { method: 'DELETE' });
        await renderUser();
        alert('管理员删除成功');
    } catch (error) {
        alert(error.message || '管理员删除失败');
    }
}

async function restoreAdminUser(id) {
    try {
        await requestAdminApi(`/${id}/restore`, { method: 'POST' });
        await renderUser();
        alert('管理员恢复成功');
    } catch (error) {
        alert(error.message || '管理员恢复失败');
    }
}

// 页面加载初始化
window.onload = function () {
    renderPending();
    renderPendingStats();
    renderOfficial();
    renderCategory();
    renderUser();
    initAuthState();
};

// 初始化登录状态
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

// 打开登录注册弹窗
function openAuthModal(type) {
    showElement('authModal');
    switchModal(type);
}

// 切换登录/注册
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

// 登录逻辑
async function handleLogin() {
    clearAllTips();
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value.trim();

    if (!username) {
        showTip('tip_loginUsername','请输入账号');
        return;
    }
    if (!password) {
        showTip('tip_loginPassword','请输入密码');
        return;
    }

    const body = new URLSearchParams();
    body.append('username', username);
    body.append('password', password);
    body.append('grant_type', 'password');
    body.append('scope', '');

    try {
        const data = await requestAdminApi('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body
        });

        localStorage.setItem('token', data.access_token);
        localStorage.setItem('username', data.nickname || username);
        localStorage.setItem('role', data.role || '');
        initAuthState();
        hideElement('authModal');
        // 登录后自动刷新所有表格，无需手动刷新页面
        renderPending();
        renderPendingStats();
        renderOfficial();
        renderCategory();
        renderUser();
        alert('登录成功');
    } catch (error) {
        alert(error.message || '账号或密码错误');
    }
}

// 注册逻辑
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
    if (!username) {showTip('tip_regUsername','请填写账号');hasErr=true;}
    if (!pwd) {showTip('tip_regPassword','请填写密码');hasErr=true;}
    if (pwd !== cpwd) {showTip('tip_regConfirmPwd','两次密码不一致');hasErr=true;}
    if(hasErr) return;

    try {
        await requestAdminApi('/', {
            method: 'POST',
            body: JSON.stringify({
                username,
                password: pwd,
                nickname: username,
                role: 'manager'
            })
        });

        await renderUser();
        alert('管理员创建成功');
        hideElement('authModal');
    } catch (error) {
        alert(error.message || '管理员创建失败');
    }
}

// 退出登录
async function handleLogout() {
    try {
        if (localStorage.getItem('token')) {
            await requestAdminApi('/logout', { method: 'POST' });
        }
    } catch (error) {
        console.warn('Logout request failed:', error);
    } finally {
        clearAdminAuth();
        initAuthState();
        // 退出后清空所有表格内容
        renderPending();
        renderOfficial();
        renderCategory();
        renderUser();
        alert('已退出登录');
    }
}

// 侧边栏导航切换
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