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
const PAGE_SIZE_OPTIONS = [8, 10, 20, 50, 100];
let pendingPage = 1;
let officialPage = 1;
let categoryPage = 1;
let userPage = 1;
let pendingPageSize = 8;
let officialPageSize = 8;
let categoryPageSize = 10;
let userPageSize = 10;
let pendingTotal = 0;
let officialTotal = 0;
let categoryTotal = 0;
let userTotal = 0;

// 状态筛选变量
let pendingStatusFilter = '';

// 日期筛选变量
let pendingDateStart = '';
let pendingDateEnd = '';
let officialDateStart = '';
let officialDateEnd = '';
let categoryDateStart = '';
let categoryDateEnd = '';
let categoryUpdateDateStart = '';
let categoryUpdateDateEnd = '';
let userDateStart = '';
let userDateEnd = '';
let deviceDateStart = '';
let deviceDateEnd = '';
let searchLogDateStart = '';
let searchLogDateEnd = '';

// 设备管理变量
let deviceSortField = 'device_id';
let deviceSortOrder = 'asc';
let devicePage = 1;
let devicePageSize = 10;
let deviceTotal = 0;
let deviceRequestId = 0;
let deviceDataCache = [];

// 搜索日志管理变量
let searchLogSortField = 'id';
let searchLogSortOrder = 'asc';
let searchLogPage = 1;
let searchLogPageSize = 10;
let searchLogTotal = 0;
let searchLogRequestId = 0;
let searchLogDataCache = [];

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

function formatDate(value) {
    if (!value) return '-';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleDateString('zh-CN');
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
    paginationContainer.className = 'pagination';

    // 显示总计数量
    const totalSpan = document.createElement('span');
    totalSpan.className = 'pagination-info';
    totalSpan.innerHTML = `总计 <strong>${total}</strong>`;
    paginationContainer.appendChild(totalSpan);

    // 每页条数选择
    const pageSizeContainer = document.createElement('span');
    pageSizeContainer.className = 'pagination-pagesize-container';
    
    const pageSizeSelect = document.createElement('select');
    pageSizeSelect.className = 'pagination-pagesize';
    PAGE_SIZE_OPTIONS.forEach(opt => {
        const option = document.createElement('option');
        option.value = opt;
        option.textContent = opt;
        if (opt === pageSize) option.selected = true;
        pageSizeSelect.appendChild(option);
    });
    pageSizeSelect.onchange = (e) => {
        const newSize = parseInt(e.target.value);
        pageSizeCallback(newSize);
    };
    
    pageSizeContainer.appendChild(pageSizeSelect);
    pageSizeContainer.appendChild(document.createTextNode(' 条/页'));
    paginationContainer.appendChild(pageSizeContainer);

    // 上一页按钮
    const prevBtn = document.createElement('button');
    prevBtn.textContent = '上一页';
    prevBtn.disabled = currentPage <= 1;
    prevBtn.className = currentPage <= 1 ? 'pagination-prev disabled' : 'pagination-prev';
    prevBtn.onclick = () => callbackFunc(currentPage - 1);
    paginationContainer.appendChild(prevBtn);

    // 页码按钮（最多显示10个页码）
    let startPage = Math.max(1, currentPage - 5);
    let endPage = Math.min(totalPage, startPage + 9);
    startPage = Math.max(1, endPage - 9);

    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.textContent = i;
        pageBtn.className = currentPage === i ? 'pagination-page active' : 'pagination-page';
        pageBtn.onclick = () => callbackFunc(i);
        paginationContainer.appendChild(pageBtn);
    }

    // 下一页按钮
    const nextBtn = document.createElement('button');
    nextBtn.textContent = '下一页';
    nextBtn.disabled = currentPage >= totalPage;
    nextBtn.className = currentPage >= totalPage ? 'pagination-next disabled' : 'pagination-next';
    nextBtn.onclick = () => callbackFunc(currentPage + 1);
    paginationContainer.appendChild(nextBtn);

    // Go to 输入框
    const goToDiv = document.createElement('div');
    goToDiv.className = 'page-jump';
    goToDiv.innerHTML = `跳转到 <input type="number" min="1" max="${totalPage}" value="${currentPage}" class="jump-input">`;
    const gotoInput = goToDiv.querySelector('.jump-input');
    gotoInput.onkeydown = (e) => {
        if (e.key === 'Enter') {
            const targetPage = parseInt(gotoInput.value) || 1;
            const validPage = Math.max(1, Math.min(totalPage, targetPage));
            callbackFunc(validPage);
        }
    };
    paginationContainer.appendChild(goToDiv);

    // 页码统计
    const pageTotal = document.createElement('span');
    pageTotal.className = 'page-total';
    pageTotal.textContent = `第 ${currentPage} / ${totalPage} 页`;
    paginationContainer.appendChild(pageTotal);

    box.appendChild(paginationContainer);
}

// 状态转换函数：英文转中文
function getStatusText(status) {
    const statusMap = {
        'pending': '待审核',
        'approved': '已通过',
        'rejected': '已驳回'
    };
    return statusMap[status] || status || '-';
}

// 更新表头排序状态指示器
function updateSortIndicator(module, field, order) {
    const sortableHeaders = document.querySelectorAll(`[data-sort-${module}]`);
    sortableHeaders.forEach(header => {
        header.classList.remove('sort-asc', 'sort-desc');
    });
    const activeHeader = document.querySelector(`[data-sort-${module}="${field}"]`);
    if (activeHeader) {
        activeHeader.classList.add(order === 'asc' ? 'sort-asc' : 'sort-desc');
    }
}

// 前端排序函数
function sortArrayByField(arr, field, order) {
    return [...arr].sort((a, b) => {
        const valA = a[field];
        const valB = b[field];
        
        // 处理数字类型
        if (!isNaN(valA) && !isNaN(valB)) {
            return order === 'asc' ? Number(valA) - Number(valB) : Number(valB) - Number(valA);
        }
        
        // 处理字符串类型
        const strA = String(valA || '').toLowerCase();
        const strB = String(valB || '').toLowerCase();
        if (strA < strB) return order === 'asc' ? -1 : 1;
        if (strA > strB) return order === 'asc' ? 1 : -1;
        return 0;
    });
}

// 前端分页函数
function paginateArray(arr, page, pageSize) {
    const start = (page - 1) * pageSize;
    const end = start + pageSize;
    return arr.slice(start, end);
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
    
    // 更新表头排序状态样式
    updateSortIndicator('pending', field, pendingSortOrder);
    
    renderPending(document.getElementById('pendingSearch').value.trim());
}

// 待审核书库数据缓存
let pendingBookCache = [];

async function renderPending(keyword = '') {
    const tbody = document.getElementById('pendingTbody');
    const pageBox = document.getElementById('pendingPagination');
    tbody.innerHTML = '<tr><td colspan="15" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="15" class="text-center text-muted py-4">请先登录后查看待审核书库</td></tr>';
        return;
    }

    const currentRequestId = ++pendingRequestId;

    try {
        // 获取全部数据（不分页）
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: pendingSortField,
            order: pendingSortOrder
        });
        const status = pendingStatusFilter;
        if (status && status !== '') params.set('status', status);
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/pending-books/list?${params.toString()}`);
        if (currentRequestId !== pendingRequestId) return;

        // 缓存全部数据
        pendingBookCache = pageData.list || [];
        
        // 先排序
        let sortedList = sortArrayByField(pendingBookCache, pendingSortField, pendingSortOrder);
        
        // 日期筛选
        if (pendingDateStart || pendingDateEnd) {
            sortedList = sortedList.filter(book => {
                const bookDate = new Date(book.created_at);
                if (pendingDateStart && bookDate < new Date(pendingDateStart)) return false;
                if (pendingDateEnd) {
                    const endDate = new Date(pendingDateEnd);
                    endDate.setDate(endDate.getDate() + 1); // 包含结束日期当天
                    if (bookDate >= endDate) return false;
                }
                return true;
            });
        }
        
        pendingTotal = sortedList.length;
        
        // 前端分页
        const list = paginateArray(sortedList, pendingPage, pendingPageSize);
        
        tbody.innerHTML = '';
        document.getElementById('pendingSelectAll').checked = false;

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="15" class="text-center text-muted py-4">暂无待审核图书</td></tr>';
            return;
        }

        // 获取分类名称映射
        const categoryMap = {};
        categoryDataCache.forEach(cat => {
            categoryMap[cat.id] = cat.name;
        });

        list.forEach(book => {
            // 修复封面URL
            let cover = book?.cover_url || book?.cover || '';
            if (cover) {
                if (cover.includes('doubanio.co') && !cover.includes('doubanio.com')) {
                    cover = cover.replace('doubanio.co', 'doubanio.com');
                }
                if (!cover.startsWith('http') && !cover.startsWith('/')) {
                    cover = 'https://' + cover;
                }
            }
            cover = cover || 'https://via.placeholder.com/50x65';
            
            const tr = document.createElement('tr');
            tr.innerHTML = `
            <td><input type="checkbox" class="pending-select" value="${book.id}"></td>
            <td><img src="${cover}" width="50" height="65" onerror="this.src='https://via.placeholder.com/50x65'" style="object-fit: cover;"></td>
            <td>${book.id}</td>
            <td>${book.title || ''}</td>
            <td>${book.isbn || '-'}</td>
            <td>${book.author || ''}</td>
            <td>${book.publisher || ''}</td>
            <td>${formatDate(book.publish_date) || '-'}</td>
            <td>${categoryMap[book.category_id] || '-'}</td>
            <td style="max-width: 150px;">${book.summary || '-'}</td>
            <td style="max-width: 150px;">${book.rejected_reason || '-'}</td>
            <td>${getStatusText(book.status)}</td>
            <td>${formatDateTime(book.created_at)}</td>
            <td>${formatDateTime(book.updated_at) || '-'}</td>
            <td>
                <button class="btn btn-sm btn-primary me-1" onclick="confirmToOfficial(${book.id})">通过</button>
                <button class="btn btn-sm btn-warning-custom me-1" onclick="rejectPendingBook(${book.id})">驳回</button>
                <button class="btn btn-sm btn-edit me-1" onclick="openPendingBookModal(${book.id})">编辑</button>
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
            tbody.innerHTML = `<tr><td colspan="15" class="text-center text-danger py-4">${error.message || '待审核书库加载失败'}</td></tr>`;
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
// 正式书库数据缓存
let officialBookCache = [];

function sortOfficial(field) {
    if (officialSortField === field) {
        officialSortOrder = officialSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        officialSortField = field;
        officialSortOrder = 'asc';
    }
    officialPage = 1;
    
    // 更新表头排序状态样式
    updateSortIndicator('official', field, officialSortOrder);
    
    renderOfficial(document.getElementById('officialSearch').value.trim());
}

async function renderOfficial(keyword = '') {
    const tbody = document.getElementById('officialTbody');
    const pageBox = document.getElementById('officialPagination');
    tbody.innerHTML = '<tr><td colspan="13" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="13" class="text-center text-muted py-4">请先登录后查看正式书库</td></tr>';
        return;
    }

    const currentRequestId = ++officialRequestId;

    try {
        // 获取全部数据（不分页）
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: officialSortField,
            order: officialSortOrder
        });
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/books/list?${params.toString()}`);
        if (currentRequestId !== officialRequestId) return;

        // 缓存全部数据
        officialBookCache = pageData.list || [];
        
        // 先排序
        let sortedList = sortArrayByField(officialBookCache, officialSortField, officialSortOrder);
        
        // 日期筛选
        if (officialDateStart || officialDateEnd) {
            sortedList = sortedList.filter(book => {
                const bookDate = new Date(book.created_at);
                if (officialDateStart && bookDate < new Date(officialDateStart)) return false;
                if (officialDateEnd) {
                    const endDate = new Date(officialDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (bookDate >= endDate) return false;
                }
                return true;
            });
        }
        
        officialTotal = sortedList.length;
        
        // 前端分页
        const list = paginateArray(sortedList, officialPage, officialPageSize);
        
        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="13" class="text-center text-muted py-4">暂无正式书籍数据</td></tr>';
            return;
        }

        // 获取分类名称映射
        const categoryMap = {};
        categoryDataCache.forEach(cat => {
            categoryMap[cat.id] = cat.name;
        });

        list.forEach(book => {
            // 修复封面URL - 处理不完整的URL
            let cover = book?.cover_url || book?.cover || '';
            if (cover) {
                // 修复不完整的doubanio域名
                if (cover.includes('doubanio.co') && !cover.includes('doubanio.com')) {
                    cover = cover.replace('doubanio.co', 'doubanio.com');
                }
                // 确保URL完整
                if (!cover.startsWith("http") && !cover.startsWith("/")) {
                    cover = "https://" + cover;
                }
            }
            cover = cover || 'https://via.placeholder.com/50x65';
            
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><img src="${cover}" width="50" height="65" onerror="this.src='https://via.placeholder.com/50x65'" style="object-fit: cover;"></td>
                <td>${book.id || '-'}</td>
                <td>${book.title || ''}</td>
                <td>${book.isbn || '-'}</td>
                <td>${book.author || ''}</td>
                <td>${book.publisher || ''}</td>
                <td>${formatDate(book.publish_date) || '-'}</td>
                <td>${categoryMap[book.category_id] || '-'}</td>
                <td>${book.stock ?? 0}</td>
                <td>${formatDateTime(book.created_at)}</td>
                <td>${formatDateTime(book.updated_at) || '-'}</td>
                <td style="max-width: 200px;">${book.summary || '-'}</td>
                <td>
                    <div class="action-buttons">
                        <button class="btn btn-sm btn-info" onclick="openBookDetail(${book.id})">详情</button>
                        <button class="btn btn-sm btn-edit" onclick="openEditBook(${book.id})">编辑</button>
                        <button class="btn btn-sm btn-danger" onclick="deleteBook(${book.id})">删除</button>
                    </div>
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
            tbody.innerHTML = `<tr><td colspan="13" class="text-center text-danger py-4">${error.message || '正式书库加载失败'}</td></tr>`;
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
// 分类数据缓存
let categoryDataCache = [];

function sortCategory(field) {
    if (categorySortField === field) {
        categorySortOrder = categorySortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        categorySortField = field;
        categorySortOrder = 'asc';
    }
    categoryPage = 1;
    
    // 更新表头排序状态样式
    updateSortIndicator('category', field, categorySortOrder);
    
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
        // 获取全部数据（不分页）
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: categorySortField,
            order: categorySortOrder
        });
        const pageData = await requestAdminApi(`/categories/list?${params.toString()}`);
        if (currentRequestId !== categoryRequestId) return;

        // 缓存全部数据
        categoryDataCache = pageData.list || [];
        
        // 先排序
        let sortedList = sortArrayByField(categoryDataCache, categorySortField, categorySortOrder);
        
        // 创建日期筛选
        if (categoryDateStart || categoryDateEnd) {
            sortedList = sortedList.filter(cat => {
                const catDate = new Date(cat.created_at);
                if (categoryDateStart && catDate < new Date(categoryDateStart)) return false;
                if (categoryDateEnd) {
                    const endDate = new Date(categoryDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (catDate >= endDate) return false;
                }
                return true;
            });
        }
        
        // 更新日期筛选
        if (categoryUpdateDateStart || categoryUpdateDateEnd) {
            sortedList = sortedList.filter(cat => {
                const catDate = new Date(cat.updated_at);
                if (categoryUpdateDateStart && catDate < new Date(categoryUpdateDateStart)) return false;
                if (categoryUpdateDateEnd) {
                    const endDate = new Date(categoryUpdateDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (catDate >= endDate) return false;
                }
                return true;
            });
        }
        
        categoryTotal = sortedList.length;
        
        // 前端分页
        const list = paginateArray(sortedList, categoryPage, categoryPageSize);
        categoryCache = sortedList;
        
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
                    <button class="btn btn-sm btn-edit me-1" onclick="openCategoryModal(${cat.id})">编辑</button>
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
    
    // 更新表头排序状态样式
    updateSortIndicator('user', field, userSortOrder);
    
    renderUser();
}

// 用户数据缓存
let userDataCache = [];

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
        // 获取全部数据（不分页）
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: userSortField,
            order: userSortOrder
        });
        const pageData = await requestAdminApi(`/list?${params.toString()}`);
        if (currentRequestId !== userRequestId) return;

        // 缓存全部数据
        userDataCache = pageData.list || [];
        
        // 先排序
        let sortedList = sortArrayByField(userDataCache, userSortField, userSortOrder);
        
        // 日期筛选
        if (userDateStart || userDateEnd) {
            sortedList = sortedList.filter(user => {
                const userDate = new Date(user.created_at);
                if (userDateStart && userDate < new Date(userDateStart)) return false;
                if (userDateEnd) {
                    const endDate = new Date(userDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (userDate >= endDate) return false;
                }
                return true;
            });
        }
        
        userTotal = sortedList.length;
        
        // 前端分页
        const list = paginateArray(sortedList, userPage, userPageSize);
        
        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">暂无管理员数据</td></tr>';
            return;
        }

        // 获取当前登录用户的角色
        const currentRole = localStorage.getItem('role');
        const isSuperAdmin = currentRole === 'admin';

        list.forEach(admin => {
            const tr = document.createElement('tr');
            const displayName = admin.nickname ? `${admin.username} (${admin.nickname})` : admin.username;
            const statusText = admin.is_active ? '' : ' / 已停用';
            
            // 只有超级管理员才能看到操作按钮
            let actionButtons = '-';
            if (isSuperAdmin) {
                const statusAction = admin.is_active
                    ? `<button class="btn btn-sm btn-danger" onclick="deleteAdminUser(${admin.id})">删除</button>`
                    : `<button class="btn btn-sm btn-success" onclick="restoreAdminUser(${admin.id})">恢复</button>`;
                actionButtons = `
                    <button class="btn btn-sm btn-edit me-1" onclick="openEditUser(${admin.id})">编辑权限</button>
                    ${statusAction}
                `;
            }

            tr.innerHTML = `
                <td>${admin.id}</td>
                <td>${displayName}</td>
                <td>${getAdminRoleText(admin.role)}${statusText}</td>
                <td>${formatDateTime(admin.created_at)}</td>
                <td>${actionButtons}</td>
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
        const status = pendingStatusFilter;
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
            document.getElementById("pendingBookCategoryId").value = book.category_id || "";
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
    const id = document.getElementById("pendingBookId").value;
    const title = document.getElementById("pendingBookTitle").value.trim();
    const author = document.getElementById("pendingBookAuthor").value.trim();
    const isbn = document.getElementById("pendingBookIsbn").value.trim();
    const coverFile = document.getElementById("pendingBookCoverFile").files[0];
    let hasError = false;
    if (!title) {
        showTip("tip_pendingBookTitle", "请填写图书名称");
        hasError = true;
    }
    if (!author) {
        showTip("tip_pendingBookAuthor", "请填写作者");
        hasError = true;
    }
    if (!isbn) {
        showTip("tip_pendingBookIsbn", "请填写ISBN");
        hasError = true;
    }
    if (isbn && isbn.length < 10) {
        showTip("tip_pendingBookIsbn", "ISBN 长度不能少于 10 位");
        hasError = true;
    }
    if (!coverFile && !id) {
        showTip("tip_pendingBookCoverFile", "请上传封面图片");
        hasError = true;
    }
    if (hasError) return;

    const payload = {
        title: title,
        author: author,
        isbn: isbn || null,
        publisher:
            document.getElementById("pendingBookPublisher").value.trim() ||
            null,
        publish_date:
            document.getElementById("pendingBookPublishDate").value || null,
        category_id: (function () {
            const val = document
                .getElementById("pendingBookCategoryId")
                .value.trim();
            return val && !isNaN(val) ? Number(val) : null;
        })(),
        search_keyword:
            document.getElementById("pendingBookSearchKeyword").value.trim() ||
            null,
        summary:
            document.getElementById("pendingBookSummary").value.trim() || null,
    };

    const formData = new FormData();
    formData.append("data", JSON.stringify(payload));  
    if (coverFile) {
        formData.append("cover_file", coverFile);
    }

    try {
        await requestAdminApi(id ? `/pending-books/${id}` : "/pending-books", {
            method: id ? "PUT" : "POST",
            body: formData,
            headers: {}, 
        });
        hideElement("pendingBookModal");
        await renderPending(
            document.getElementById("pendingSearch").value.trim(),
        );
        await renderPendingStats();
        alert(id ? "待审核图书更新成功" : "待审核图书添加成功");
    } catch (error) {
        alert(error.message || "待审核图书保存失败");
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
        document.getElementById("editBookId").value = book.id;
        document.getElementById("editBookName").value = book.title || "";
        document.getElementById("editBookAuthor").value = book.author || "";
        document.getElementById("editBookIsbn").value = book.isbn || "";
        document.getElementById("editBookPublisher").value =
            book.publisher || "";
        document.getElementById("editBookStock").value = book.stock || 0;
        // 每次打开弹窗时，清空之前选择的文件
        const coverInput = document.getElementById("editBookCoverFile");
        if (coverInput) coverInput.value = "";
        showElement("editBookModal");
    } catch (error) { alert(error.message || '图书详情获取失败'); }
}

function fileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => resolve(reader.result);
        reader.onerror = (error) => reject(error);
    });
}

async function saveEditBook() {
    clearAllTips();
    const id = Number(document.getElementById("editBookId").value);
    const name = document.getElementById("editBookName").value.trim();
    const author = document.getElementById("editBookAuthor").value.trim();
    const isbn = document.getElementById("editBookIsbn").value.trim();
    const stock = document.getElementById("editBookStock").value.trim();
    // 获取选中的文件
    const coverFile = document.getElementById("editBookCoverFile").files[0];
    let hasError = false;
    if (!name) {
        showTip("tip_editBookName", "请填写图书名称");
        hasError = true;
    }
    if (!author) {
        showTip("tip_editBookAuthor", "请填写作者");
        hasError = true;
    }
    if (!isbn) {
        showTip("tip_editBookIsbn", "请填写ISBN");
        hasError = true;
    }
    if (!stock) {
        showTip("tip_editBookStock", "请填写库存数量");
        hasError = true;
    }
    if (hasError) return;

    const payload = {
        title: name,
        author: author,
        isbn: isbn || null,
        publisher:
            document.getElementById("editBookPublisher").value.trim() || null,
        stock: Number(stock),
    };

    const formData = new FormData();
    formData.append("data", JSON.stringify(payload));
    if (coverFile) {
        formData.append("cover_file", coverFile);
    }

    try {
        await requestAdminApi(`/books/${id}`, {
            method: "PUT",
            body: formData,
            headers: {}, // 拦截 application/json
        });
        hideElement("editBookModal");
        await renderOfficial(
            document.getElementById("officialSearch").value.trim(),
        );
        alert("图书信息修改成功");
    } catch (error) {
        alert(error.message || "图书信息修改失败");
    }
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
    const title = document.getElementById("createBookTitle").value.trim();
    const author = document.getElementById("createBookAuthor").value.trim();
    const isbn = document.getElementById("createBookIsbn").value.trim();
    const stock = document.getElementById("createBookStock").value.trim();
    const coverFile = document.getElementById("createBookCoverFile").files[0];
    let hasError = false;
    if (!title) {
        showTip("tip_createBookTitle", "请填写图书名称");
        hasError = true;
    }
    if (!author) {
        showTip("tip_createBookAuthor", "请填写作者");
        hasError = true;
    }
    if (!isbn) {
        showTip("tip_createBookIsbn", "请填写ISBN");
        hasError = true;
    }
    if (!stock) {
        showTip("tip_createBookStock", "请填写库存");
        hasError = true;
    }
    if (!coverFile) {
        showTip("tip_createBookCoverFile", "请上传封面图片");
        hasError = true;
    }
    if (hasError) return;
    const payload = {
        title: title,
        author: author,
        isbn: isbn || null,
        stock: Number(stock),
        publisher:
            document.getElementById("createBookPublisher").value.trim() || null,
        publish_date:
            document.getElementById("createBookPublishDate").value || null,
        summary:
            document.getElementById("createBookSummary").value.trim() || null,
    };

    const formData = new FormData();
    formData.append("data", JSON.stringify(payload));
    formData.append("cover_file", coverFile);

    try {
        await requestAdminApi("/books", {
            method: "POST",
            body: formData,
            headers: {},
        });
        hideElement("createBookModal");
        await renderOfficial(
            document.getElementById("officialSearch").value.trim(),
        );
        alert("图书创建成功");
    } catch (err) {
        alert(err.message);
    }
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
    renderDevices();
    renderSearchLogs();
    initAuthState();
};

function initAuthState() {
    const token = localStorage.getItem('token');
    const username = localStorage.getItem('username') || '管理员';
    const role = localStorage.getItem('role');
    if (token) {
        hideElement('unloginState');
        showElement('loginState');
        document.getElementById('currentUsername').textContent = username;
        
        // 只有超级管理员才能看到添加成员按钮
        if (role === 'admin') {
            showElement('addAdminBtn');
        } else {
            hideElement('addAdminBtn');
        }
    } else {
        showElement('unloginState');
        hideElement('loginState');
        hideElement('addAdminBtn');
    }
}

function openAuthModal(type) {
    showElement('authModal');
    if (type === 'login') {
        showElement('loginBox');
        hideElement('registerBox');
    } else {
        hideElement('loginBox');
        showElement('registerBox');
    }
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
        localStorage.setItem('username', username);  // 保存登录账号
        localStorage.setItem('role', data.role || '');
        localStorage.setItem('createdAt', data.created_at || '');
        localStorage.setItem('lastLoginAt', data.last_login_at || '');
        localStorage.setItem('adminNickname', data.nickname || username);  // 保存昵称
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
    
    // 检查是否已登录
    if (!localStorage.getItem('token')) {
        alert('请先登录管理员账号后再创建新管理员');
        switchModal('login');
        return;
    }
    
    let hasErr = false;
    if (!username) { showTip('tip_regUsername', '请填写账号'); hasErr = true; }
    if (!pwd) { showTip('tip_regPassword', '请填写密码'); hasErr = true; }
    if (pwd.length < 6) { showTip('tip_regPassword', '密码长度不能少于6位'); hasErr = true; }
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
        
        // 清空注册表单
        document.getElementById('regUsername').value = '';
        document.getElementById('regPassword').value = '';
        document.getElementById('regConfirmPwd').value = '';
    } catch (error) { 
        alert(error.message || '创建失败'); 
    }
}

// 添加管理员弹窗相关函数
function showAddAdminModal() {
    // 清空表单
    document.getElementById('addAdminUsername').value = '';
    document.getElementById('addAdminNickname').value = '';
    document.getElementById('addAdminPassword').value = '';
    document.getElementById('addAdminConfirmPwd').value = '';
    document.getElementById('addAdminRole').value = 'manager';
    clearAddAdminTips();
    showElement('addAdminModal');
}

function clearAddAdminTips() {
    hideElement('tip_addAdminUsername');
    hideElement('tip_addAdminPassword');
    hideElement('tip_addAdminConfirmPwd');
}

async function handleAddAdmin() {
    clearAddAdminTips();
    const username = document.getElementById('addAdminUsername').value.trim();
    const nickname = document.getElementById('addAdminNickname').value.trim();
    const pwd = document.getElementById('addAdminPassword').value.trim();
    const cpwd = document.getElementById('addAdminConfirmPwd').value.trim();
    const role = document.getElementById('addAdminRole').value;
    
    let hasErr = false;
    if (!username) { showTip('tip_addAdminUsername', '请填写账号'); hasErr = true; }
    if (!pwd) { showTip('tip_addAdminPassword', '请填写密码'); hasErr = true; }
    if (pwd.length < 6) { showTip('tip_addAdminPassword', '密码长度不能少于6位'); hasErr = true; }
    if (pwd !== cpwd) { showTip('tip_addAdminConfirmPwd', '两次密码不一致'); hasErr = true; }
    if (hasErr) return;
    
    try {
        await requestAdminApi('/', {
            method: 'POST',
            body: JSON.stringify({ 
                username, 
                password: pwd, 
                nickname: nickname || username, 
                role 
            })
        });
        
        await renderUser();
        alert('成员添加成功');
        hideElement('addAdminModal');
    } catch (error) { 
        alert(error.message || '添加失败'); 
    }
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
        
        // 根据不同模块执行对应的渲染函数
        if (target === 'profile-manage') {
            renderProfile();
        }
    });
});

// 点击遮罩关闭弹窗
document.querySelectorAll('.modal-overlay').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) hideElement(modal.id);
    });
});

// ====================== 批量导入功能 ======================
// 存储解析后的数据
let importedBooksData = [];

function openBatchImportModal() {
    // 清空之前的数据
    document.getElementById('importFile').value = '';
    document.getElementById('previewContainer').style.display = 'none';
    document.getElementById('jsonPreviewContainer').style.display = 'none';
    document.getElementById('submitImportBtn').disabled = true;
    document.getElementById('importError').classList.add('d-none');
    document.getElementById('importError').textContent = '';
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('batchImportModal'));
    modal.show();
}

function handleFileUpload() {
    const fileInput = document.getElementById('importFile');
    const file = fileInput.files[0];
    
    if (!file) return;
    
    // 验证文件类型
    const fileName = file.name.toLowerCase();
    if (!fileName.endsWith('.xlsx') && !fileName.endsWith('.xls')) {
        showImportError('请选择有效的Excel文件（.xlsx 或 .xls）');
        return;
    }
    
    // 读取文件
    const reader = new FileReader();
    reader.onload = function(e) {
        try {
            const data = new Uint8Array(e.target.result);
            const workbook = XLSX.read(data, { type: 'array' });
            
            // 获取第一个工作表
            const worksheet = workbook.Sheets[workbook.SheetNames[0]];
            
            // 转换为JSON
            const jsonData = XLSX.utils.sheet_to_json(worksheet);
            
            // 解析并验证数据
            parseAndPreviewData(jsonData);
        } catch (error) {
            showImportError('文件解析失败，请确保文件格式正确');
            console.error('Excel解析错误:', error);
        }
    };
    
    reader.onerror = function() {
        showImportError('文件读取失败');
    };
    
    reader.readAsArrayBuffer(file);
}

function parseAndPreviewData(jsonData) {
    if (!jsonData || jsonData.length === 0) {
        showImportError('Excel文件中没有数据');
        return;
    }
    
    // 定义期望的表头映射
    const headerMapping = {
        '图书名称': 'title',
        '书名': 'title',
        'title': 'title',
        'name': 'title',
        '书名称': 'title',
        '作者': 'author',
        '著者': 'author',
        'writer': 'author',
        '出版社': 'publisher',
        '出版单位': 'publisher',
        'ISBN': 'isbn',
        'isbn': 'isbn',
        '简介': 'description',
        '描述': 'description',
        '内容简介': 'description',
        'summary': 'description'
    };
    
    // 解析数据
    importedBooksData = jsonData.map((row, index) => {
        const book = {
            title: '',
            author: '',
            publisher: '',
            isbn: '',
            description: ''
        };
        
        // 遍历行数据，映射到标准字段
        for (const [key, value] of Object.entries(row)) {
            const normalizedKey = String(key).trim();
            const mappedField = headerMapping[normalizedKey];
            if (mappedField) {
                book[mappedField] = String(value || '').trim();
            }
        }
        
        return book;
    }).filter(book => book.title); // 过滤掉没有书名的行
    
    // 验证数据
    const errors = [];
    importedBooksData.forEach((book, index) => {
        if (!book.title) errors.push(`第 ${index + 2} 行：缺少图书名称`);
        if (!book.author) errors.push(`第 ${index + 2} 行：缺少作者`);
    });
    
    if (errors.length > 0) {
        showImportError(errors.slice(0, 5).join('<br>') + (errors.length > 5 ? `...还有 ${errors.length - 5} 条错误` : ''));
        return;
    }
    
    // 渲染预览表格
    renderPreviewTable();
    
    // 显示JSON预览
    showJsonPreview();
    
    // 启用提交按钮
    document.getElementById('submitImportBtn').disabled = false;
    hideImportError();
}

function renderPreviewTable() {
    const tbody = document.getElementById('previewTableBody');
    tbody.innerHTML = '';
    
    importedBooksData.forEach((book, index) => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${index + 1}</td>
            <td>${book.title || '-'}</td>
            <td>${book.author || '-'}</td>
            <td>${book.publisher || '-'}</td>
            <td>${book.isbn || '-'}</td>
            <td>${book.description ? book.description.substring(0, 30) + (book.description.length > 30 ? '...' : '') : '-'}</td>
            <td><span class="badge bg-success">有效</span></td>
        `;
        tbody.appendChild(row);
    });
    
    document.getElementById('previewCount').textContent = importedBooksData.length;
    document.getElementById('previewContainer').style.display = 'block';
}

function showJsonPreview() {
    const jsonData = importedBooksData.map(book => ({
        title: book.title,
        author: book.author,
        publisher: book.publisher || null,
        isbn: book.isbn || null,
        description: book.description || null,
        cover_url: null,
        status: 'pending'
    }));
    
    document.getElementById('jsonPreview').textContent = JSON.stringify(jsonData, null, 2);
    document.getElementById('jsonPreviewContainer').style.display = 'block';
}

function showImportError(message) {
    const errorDiv = document.getElementById('importError');
    errorDiv.innerHTML = message;
    errorDiv.classList.remove('d-none');
    document.getElementById('submitImportBtn').disabled = true;
}

function hideImportError() {
    document.getElementById('importError').classList.add('d-none');
}

async function submitBatchImport() {
    if (importedBooksData.length === 0) {
        alert('没有可导入的数据');
        return;
    }
    
    if (!confirm(`确定要导入 ${importedBooksData.length} 条待审核书籍吗？`)) {
        return;
    }
    
    try {
        // 构建请求数据
        const requestData = importedBooksData.map(book => ({
            title: book.title,
            author: book.author,
            publisher: book.publisher || null,
            isbn: book.isbn || null,
            summary: book.description || null,
            cover_url: null,
        }));
        
        // 批量提交
        await requestAdminApi('/pending-books/batch', {
            method: 'POST',
            body: JSON.stringify(requestData)
        });
        
        // 关闭模态框
        const modal = bootstrap.Modal.getInstance(document.getElementById('batchImportModal'));
        modal.hide();
        
        // 刷新页面数据
        await renderPending(document.getElementById('pendingSearch').value.trim());
        await renderPendingStats();
        
        alert(`成功导入 ${importedBooksData.length} 条待审核书籍`);
    } catch (error) {
        alert(error.message || '批量导入失败');
    }
}

// 状态筛选弹窗功能
function showStatusFilterPopup(event) {
    event.stopPropagation();
    // 设置弹窗中当前选中的值
    const radioButtons = document.querySelectorAll('input[name="statusFilter"]');
    radioButtons.forEach(radio => {
        radio.checked = radio.value === pendingStatusFilter;
    });
    showElement('statusFilterModal');
}

function applyStatusFilter() {
    const selectedStatus = document.querySelector('input[name="statusFilter"]:checked').value;
    pendingStatusFilter = selectedStatus;
    hideElement('statusFilterModal');
    // 重新渲染待审核列表
    renderPending(document.getElementById('pendingSearch').value.trim());
}

// 日期筛选弹窗功能
function showDateFilterPopup(event) {
    event.stopPropagation();
    // 设置弹窗中当前选中的值
    document.getElementById('dateFilterStart').value = pendingDateStart;
    document.getElementById('dateFilterEnd').value = pendingDateEnd;
    showElement('dateFilterModal');
}

function applyDateFilter() {
    pendingDateStart = document.getElementById('dateFilterStart').value;
    pendingDateEnd = document.getElementById('dateFilterEnd').value;
    hideElement('dateFilterModal');
    pendingPage = 1;
    // 重新渲染待审核列表
    renderPending(document.getElementById('pendingSearch').value.trim());
}

function clearDateFilter() {
    pendingDateStart = '';
    pendingDateEnd = '';
    document.getElementById('dateFilterStart').value = '';
    document.getElementById('dateFilterEnd').value = '';
    hideElement('dateFilterModal');
    pendingPage = 1;
    // 重新渲染待审核列表
    renderPending(document.getElementById('pendingSearch').value.trim());
}

// 正式书库日期筛选
function showOfficialDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('officialDateFilterStart').value = officialDateStart;
    document.getElementById('officialDateFilterEnd').value = officialDateEnd;
    showElement('officialDateFilterModal');
}

function applyOfficialDateFilter() {
    officialDateStart = document.getElementById('officialDateFilterStart').value;
    officialDateEnd = document.getElementById('officialDateFilterEnd').value;
    hideElement('officialDateFilterModal');
    officialPage = 1;
    renderOfficial(document.getElementById('officialSearch').value.trim());
}

function clearOfficialDateFilter() {
    officialDateStart = '';
    officialDateEnd = '';
    document.getElementById('officialDateFilterStart').value = '';
    document.getElementById('officialDateFilterEnd').value = '';
    hideElement('officialDateFilterModal');
    officialPage = 1;
    renderOfficial(document.getElementById('officialSearch').value.trim());
}

// 分类管理创建日期筛选
function showCategoryDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('categoryDateFilterStart').value = categoryDateStart;
    document.getElementById('categoryDateFilterEnd').value = categoryDateEnd;
    showElement('categoryDateFilterModal');
}

function applyCategoryDateFilter() {
    categoryDateStart = document.getElementById('categoryDateFilterStart').value;
    categoryDateEnd = document.getElementById('categoryDateFilterEnd').value;
    hideElement('categoryDateFilterModal');
    categoryPage = 1;
    renderCategory();
}

function clearCategoryDateFilter() {
    categoryDateStart = '';
    categoryDateEnd = '';
    document.getElementById('categoryDateFilterStart').value = '';
    document.getElementById('categoryDateFilterEnd').value = '';
    hideElement('categoryDateFilterModal');
    categoryPage = 1;
    renderCategory();
}

// 分类管理更新日期筛选
function showCategoryUpdateDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('categoryUpdateDateFilterStart').value = categoryUpdateDateStart;
    document.getElementById('categoryUpdateDateFilterEnd').value = categoryUpdateDateEnd;
    showElement('categoryUpdateDateFilterModal');
}

function applyCategoryUpdateDateFilter() {
    categoryUpdateDateStart = document.getElementById('categoryUpdateDateFilterStart').value;
    categoryUpdateDateEnd = document.getElementById('categoryUpdateDateFilterEnd').value;
    hideElement('categoryUpdateDateFilterModal');
    categoryPage = 1;
    renderCategory();
}

function clearCategoryUpdateDateFilter() {
    categoryUpdateDateStart = '';
    categoryUpdateDateEnd = '';
    document.getElementById('categoryUpdateDateFilterStart').value = '';
    document.getElementById('categoryUpdateDateFilterEnd').value = '';
    hideElement('categoryUpdateDateFilterModal');
    categoryPage = 1;
    renderCategory();
}

// 用户权限管理日期筛选
function showUserDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('userDateFilterStart').value = userDateStart;
    document.getElementById('userDateFilterEnd').value = userDateEnd;
    showElement('userDateFilterModal');
}

function applyUserDateFilter() {
    userDateStart = document.getElementById('userDateFilterStart').value;
    userDateEnd = document.getElementById('userDateFilterEnd').value;
    hideElement('userDateFilterModal');
    userPage = 1;
    renderUser();
}

function clearUserDateFilter() {
    userDateStart = '';
    userDateEnd = '';
    document.getElementById('userDateFilterStart').value = '';
    document.getElementById('userDateFilterEnd').value = '';
    hideElement('userDateFilterModal');
    userPage = 1;
    renderUser();
}

// ==================== 设备管理模块 ====================

function sortDevice(field) {
    if (deviceSortField === field) {
        deviceSortOrder = deviceSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        deviceSortField = field;
        deviceSortOrder = 'asc';
    }
    devicePage = 1;
    updateSortIndicator('device', field, deviceSortOrder);
    renderDevices();
}

async function renderDevices() {
    const tbody = document.getElementById('deviceTbody');
    const pageBox = document.getElementById('devicePagination');
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">请先登录后查看设备列表</td></tr>';
        return;
    }

    const currentRequestId = ++deviceRequestId;
    try {
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: deviceSortField,
            order: deviceSortOrder
        });
        const pageData = await requestAdminApi(`/devices/list?${params.toString()}`);
        if (currentRequestId !== deviceRequestId) return;

        deviceDataCache = pageData.list || [];
        let sortedList = sortArrayByField(deviceDataCache, deviceSortField, deviceSortOrder);

        // 日期筛选
        if (deviceDateStart || deviceDateEnd) {
            sortedList = sortedList.filter(device => {
                const deviceDate = new Date(device.created_at);
                if (deviceDateStart && deviceDate < new Date(deviceDateStart)) return false;
                if (deviceDateEnd) {
                    const endDate = new Date(deviceDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (deviceDate >= endDate) return false;
                }
                return true;
            });
        }

        deviceTotal = sortedList.length;
        const list = paginateArray(sortedList, devicePage, devicePageSize);

        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-4">暂无设备数据</td></tr>';
            return;
        }

        list.forEach((device) => {
            const tr = document.createElement("tr");
            // 注意 onclick 里的 '${device.device_id}'，因为返回的 ID 是字符串(如 dev_gj95...)，必须加单引号，否则会报错
            tr.innerHTML = `
                <td>${device.device_id}</td>
                <td>${device.os_type || "-"}</td>
                <td>${device.browser_type || "-"}</td>
                <td>${formatDateTime(device.created_at)}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="showDeviceDetail('${device.device_id}')">详情</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        renderPagination('devicePagination', devicePage, deviceTotal, devicePageSize,
            (newSize) => { devicePageSize = newSize; devicePage = 1; renderDevices(); },
            (newPage) => { devicePage = newPage; renderDevices(); }
        );
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">加载失败: ${error.message}</td></tr>`;
    }
}

function showDeviceDetail(deviceId) {
    const device = deviceDataCache.find((d) => d.device_id === deviceId);
    if (!device) return;

    alert(
        `设备详情:\n\n设备ID: ${device.device_id}\n操作系统: ${device.os_type || "-"}\n浏览器: ${device.browser_type || "-"}\n最后活跃: ${formatDateTime(device.last_active_at) || "-"}\n创建时间: ${formatDateTime(device.created_at)}`,
    );
}

function changeDevicePage(page) {
    devicePage = page;
    renderDevices();
}

function changeDevicePageSize(size) {
    devicePageSize = size;
    devicePage = 1;
    renderDevices();
}

// 设备日期筛选
function showDeviceDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('deviceDateFilterStart').value = deviceDateStart;
    document.getElementById('deviceDateFilterEnd').value = deviceDateEnd;
    showElement('deviceDateFilterModal');
}

function applyDeviceDateFilter() {
    deviceDateStart = document.getElementById('deviceDateFilterStart').value;
    deviceDateEnd = document.getElementById('deviceDateFilterEnd').value;
    hideElement('deviceDateFilterModal');
    devicePage = 1;
    renderDevices();
}

function clearDeviceDateFilter() {
    deviceDateStart = '';
    deviceDateEnd = '';
    document.getElementById('deviceDateFilterStart').value = '';
    document.getElementById('deviceDateFilterEnd').value = '';
    hideElement('deviceDateFilterModal');
    devicePage = 1;
    renderDevices();
}

// ==================== 搜索日志管理模块 ====================

function sortSearchLog(field) {
    if (searchLogSortField === field) {
        searchLogSortOrder = searchLogSortOrder === 'asc' ? 'desc' : 'asc';
    } else {
        searchLogSortField = field;
        searchLogSortOrder = 'asc';
    }
    searchLogPage = 1;
    updateSortIndicator('search-log', field, searchLogSortOrder);
    renderSearchLogs();
}

async function renderSearchLogs() {
    const tbody = document.getElementById('searchLogTbody');
    const pageBox = document.getElementById('searchLogPagination');
    const keyword = document.getElementById('searchLogKeyword')?.value.trim() || '';
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">加载中...</td></tr>';
    pageBox.innerHTML = '';

    if (!localStorage.getItem('token')) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">请先登录后查看搜索日志</td></tr>';
        return;
    }

    const currentRequestId = ++searchLogRequestId;
    try {
        const params = new URLSearchParams({
            page: '1',
            page_size: '9999',
            sort: searchLogSortField,
            order: searchLogSortOrder
        });
        if (keyword) params.set('keyword', keyword);

        const pageData = await requestAdminApi(`/search-logs/list?${params.toString()}`);
        if (currentRequestId !== searchLogRequestId) return;

        searchLogDataCache = pageData.list || [];
        let sortedList = sortArrayByField(searchLogDataCache, searchLogSortField, searchLogSortOrder);

        // 日期筛选
        if (searchLogDateStart || searchLogDateEnd) {
            sortedList = sortedList.filter(log => {
                const logDate = new Date(log.created_at);
                if (searchLogDateStart && logDate < new Date(searchLogDateStart)) return false;
                if (searchLogDateEnd) {
                    const endDate = new Date(searchLogDateEnd);
                    endDate.setDate(endDate.getDate() + 1);
                    if (logDate >= endDate) return false;
                }
                return true;
            });
        }

        searchLogTotal = sortedList.length;
        const list = paginateArray(sortedList, searchLogPage, searchLogPageSize);

        tbody.innerHTML = '';

        if (list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">暂无搜索日志</td></tr>';
            return;
        }

        list.forEach(log => {
            const tr = document.createElement('tr');
            const successText = log.is_success ? '<span style="color:green">成功</span>' : '<span style="color:red">失败</span>';
            tr.innerHTML = `
                <td>${log.id}</td>
                <td>${log.keyword || ''}</td>
                <td>${log.device_id || '-'}</td>
                <td>${successText}</td>
                <td>${log.result_type || '-'}</td>
                <td>${formatDateTime(log.created_at)}</td>
                <td>
                    <button class="btn btn-sm btn-info" onclick="showSearchLogDetail(${log.id})">详情</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        renderPagination('searchLogPagination', searchLogPage, searchLogTotal, searchLogPageSize,
            (newSize) => { searchLogPageSize = newSize; searchLogPage = 1; renderSearchLogs(); },
            (newPage) => { searchLogPage = newPage; renderSearchLogs(); }
        );
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">加载失败: ${error.message}</td></tr>`;
    }
}

function showSearchLogDetail(logId) {
    const log = searchLogDataCache.find(l => l.id === logId);
    if (!log) return;
    
    alert(`搜索日志详情:\n\nID: ${log.id}\n关键词: ${log.keyword || '-'}\n设备ID: ${log.device_id || '-'}\n是否成功: ${log.is_success ? '是' : '否'}\n结果类型: ${log.result_type || '-'}\n搜索时间: ${formatDateTime(log.created_at)}`);
}

function changeSearchLogPage(page) {
    searchLogPage = page;
    renderSearchLogs();
}

function changeSearchLogPageSize(size) {
    searchLogPageSize = size;
    searchLogPage = 1;
    renderSearchLogs();
}

// 搜索日志日期筛选
function showSearchLogDateFilterPopup(event) {
    event.stopPropagation();
    document.getElementById('searchLogDateFilterStart').value = searchLogDateStart;
    document.getElementById('searchLogDateFilterEnd').value = searchLogDateEnd;
    showElement('searchLogDateFilterModal');
}

function applySearchLogDateFilter() {
    searchLogDateStart = document.getElementById('searchLogDateFilterStart').value;
    searchLogDateEnd = document.getElementById('searchLogDateFilterEnd').value;
    hideElement('searchLogDateFilterModal');
    searchLogPage = 1;
    renderSearchLogs();
}

function clearSearchLogDateFilter() {
    searchLogDateStart = '';
    searchLogDateEnd = '';
    document.getElementById('searchLogDateFilterStart').value = '';
    document.getElementById('searchLogDateFilterEnd').value = '';
    hideElement('searchLogDateFilterModal');
    searchLogPage = 1;
    renderSearchLogs();
}

// 个人信息管理相关函数
async function renderProfile() {
    // 优先从localStorage获取信息
    const loginUsername = localStorage.getItem('username');  // 登录账号
    const role = localStorage.getItem('role');
    const nickname = localStorage.getItem('adminNickname');  // 昵称
    
    // 显示localStorage中的数据
    document.getElementById('profileUsername').value = loginUsername || '';  // 账号显示登录账号
    document.getElementById('profileNickname').value = nickname || '';       // 昵称显示昵称
    document.getElementById('profileRole').value = role === 'admin' ? '超级管理员' : '管理员';
    
    // 尝试从API获取最新信息
    try {
        const data = await requestAdminApi('/admins/me', {
            method: 'GET'
        });
        
        if (data && data.success) {
            const admin = data.data;
            document.getElementById('profileUsername').value = admin.username || loginUsername || '';
            document.getElementById('profileNickname').value = admin.nickname || nickname || '';
            document.getElementById('profileRole').value = admin.role === 'admin' ? '超级管理员' : '管理员';
            
            // 更新localStorage
            localStorage.setItem('adminNickname', admin.nickname || '');
        }
    } catch (error) {
        console.error('获取个人信息失败:', error);
        // 保持localStorage中的值不变
    }
}

async function changePassword() {
    clearProfileTips();
    const oldPassword = document.getElementById('oldPassword').value.trim();
    const newPassword = document.getElementById('newPassword').value.trim();
    const confirmPassword = document.getElementById('confirmPassword').value.trim();
    
    let hasErr = false;
    if (!oldPassword) {
        showTip('tip_oldPassword', '请输入原密码');
        hasErr = true;
    }
    if (!newPassword) {
        showTip('tip_newPassword', '请输入新密码');
        hasErr = true;
    } else if (newPassword.length < 6) {
        showTip('tip_newPassword', '密码长度不能少于6位');
        hasErr = true;
    }
    if (!confirmPassword) {
        showTip('tip_confirmPassword', '请确认新密码');
        hasErr = true;
    } else if (newPassword !== confirmPassword) {
        showTip('tip_confirmPassword', '两次输入的密码不一致');
        hasErr = true;
    }
    
    if (hasErr) return;
    
    try {
        const response = await fetch(`${ADMIN_API_BASE}/password`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                old_password: oldPassword,
                new_password: newPassword
            })
        });
        const data = await response.json().catch(() => null);
        
        if (response.ok && data?.success === true) {
            alert('密码修改成功，请重新登录');
            handleLogout();
        } else {
            showTip('tip_oldPassword', data?.message || '修改失败，请检查原密码是否正确');
        }
    } catch (error) {
        console.error('修改密码失败:', error);
        showTip('tip_oldPassword', '修改失败，请稍后重试');
    }
}

function confirmDeleteAccount() {
    if (!confirm('确定要注销账号吗？此操作不可撤销！')) {
        return;
    }
    
    if (!confirm('再次确认：注销后将永久删除您的账户，所有数据将无法恢复！')) {
        return;
    }
    
    deleteAccount();
}

async function deleteAccount() {
    try {
        const data = await requestAdminApi('/admins/me', {
            method: 'DELETE'
        });
        
        if (data && data.success) {
            alert('账号已成功注销');
            handleLogout();
        } else {
            alert(data.message || '注销失败');
        }
    } catch (error) {
        console.error('注销账号失败:', error);
        alert('注销失败，请稍后重试');
    }
}

function clearProfileTips() {
    document.getElementById('tip_oldPassword').classList.add('d-none');
    document.getElementById('tip_newPassword').classList.add('d-none');
    document.getElementById('tip_confirmPassword').classList.add('d-none');
}