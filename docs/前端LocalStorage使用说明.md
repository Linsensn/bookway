# 前端 LocalStorage 使用说明

本文档整理 BookWay 前端中 `localStorage` 的使用情况，按 AR 界面和 pages 管理界面分别说明，包括存储内容、写入时机、读取时机和移除时机。

## 1. AR 界面

相关文件：

- `frontend/ar/index.html`
- `frontend/ar/ar.js`
- `frontend/ar/utils/api.js`
- `frontend/ar/utils/camera.js`
- `frontend/js/utils/device.js`

AR 界面当前主要使用 `localStorage` 保存设备唯一标识。

### 1.1 bookway_device_id

**含义**

`bookway_device_id` 用于保存当前浏览器或设备的唯一设备 ID。

该 ID 会在 AR 识别请求中作为请求头 `X-Device-ID` 发送给后端，方便后端进行设备识别、请求追踪、日志排查和限流控制。

**写入时机**

AR 页面启动后，`frontend/ar/utils/api.js` 会调用 `getDeviceId()`。

`getDeviceId()` 定义在 `frontend/js/utils/device.js` 中。函数会先读取：

```js
localStorage.getItem("bookway_device_id")
```

如果本地不存在该值，则生成一个新的设备 ID，并写入：

```js
localStorage.setItem("bookway_device_id", deviceId)
```

生成规则大致为：

```text
dev_随机字符串_当前时间戳
```

**读取时机**

每次 AR 识别接口请求前都会使用该设备 ID。

在 `frontend/ar/utils/api.js` 中，请求会带上：

```js
headers: { "X-Device-ID": deviceId }
```

**移除时机**

当前代码中没有主动移除 `bookway_device_id` 的逻辑。

也就是说，只要用户不主动清理浏览器缓存，该设备 ID 会一直保留。

**是否属于 AR 专用**

是。AR 界面主要依赖该值完成设备识别。

## 2. pages 管理界面

相关文件：

- `frontend/pages/admin.html`
- `frontend/pages/admin.css`
- `frontend/pages/admin.js`

管理页面使用 `localStorage` 保存纯前端模拟数据，包括待确认书库、正式书库、分类列表、管理员用户和登录状态。

### 2.1 pendingBooks

**当前状态**

`pendingBooks` 已不再作为待审核书库的数据源使用。

待审核书籍管理已经改为调用后端接口：

```text
GET    /api/v1/admin/pending-books
GET    /api/v1/admin/pending-books/stats
GET    /api/v1/admin/pending-books/{pending_id}
PUT    /api/v1/admin/pending-books/{pending_id}
POST   /api/v1/admin/pending-books/{pending_id}/review
DELETE /api/v1/admin/pending-books/{pending_id}
POST   /api/v1/admin/pending-books
POST   /api/v1/admin/pending-books/batch
DELETE /api/v1/admin/pending-books/batch
POST   /api/v1/admin/pending-books/batch/review
```

**写入时机**

当前待审核书库列表、统计、新增、编辑、审核、删除和批量操作流程不再写入 `pendingBooks`。

**读取时机**

当前待审核书库流程不再读取 `pendingBooks`。

**移除时机**

当前代码没有主动移除历史遗留的 `pendingBooks`。

### 2.2 officialBooks

**当前状态**

`officialBooks` 已不再作为正式书库创建、列表、详情、更新、删除的数据源使用。

正式书库管理已经改为调用后端接口：

```text
GET    /api/v1/admin/books
POST   /api/v1/admin/books
GET    /api/v1/admin/books/{book_id}
PUT    /api/v1/admin/books/{book_id}
DELETE /api/v1/admin/books/{book_id}
```

**写入时机**

当前正式书库创建、列表、编辑和删除流程不再写入 `officialBooks`。

历史版本中的本地确认入库逻辑曾经可能写入该 key，但当前待审核和正式书库流程均已改为后端接口。

**读取时机**

当前正式书库创建、列表、搜索、详情、更新和删除流程不再读取 `officialBooks`。

**移除时机**

当前代码没有主动移除历史遗留的 `officialBooks`。

### 2.3 categories

**含义**

`categories` 是历史遗留的图书分类模拟数据 key。

当前图书分类管理已经改为后端接口数据源：

```text
POST   /api/v1/admin/categories
PUT    /api/v1/admin/categories/{id}
DELETE /api/v1/admin/categories/{id}
GET    /api/v1/admin/categories
POST   /api/v1/admin/categories/batch
DELETE /api/v1/admin/categories/batch
```

**写入时机**

当前代码不再写入 `categories`。

**读取时机**

当前分类列表、新增、编辑、删除、批量新增和批量删除流程不再读取 `categories`。

**移除时机**

当前代码没有主动移除历史遗留的 `categories`。

如果浏览器之前保存过该 key，它可能仍然存在，但已经不参与分类管理。

当前代码没有执行：

```js
localStorage.removeItem("categories")
```

### 2.4 adminUsers

**当前状态**

`adminUsers` 已不再作为管理员管理的数据源使用。

管理员登录、管理员列表、创建管理员、更新管理员、删除管理员、恢复管理员已经改为调用后端管理端接口。

当前管理员相关登录态只保留：

```text
token
username
role
```

**写入时机**

当前代码不再写入 `adminUsers`。

**读取时机**

当前代码不再读取 `adminUsers`。

**移除时机**

当前代码没有主动移除历史遗留的 `adminUsers`。如果浏览器之前保存过该 key，它可能仍然存在，但已经不参与管理员认证或管理员管理。

### 2.5 token

**含义**

`token` 表示管理员登录令牌，用于调用管理端接口时进行鉴权。

登录成功后，前端会把后端返回的 `access_token` 保存为：

```js
localStorage.setItem("token", data.access_token)
```

后续请求管理端接口时，请求头会携带：

```js
Authorization: Bearer token
```

**写入时机**

用户通过 `POST /api/v1/admin/login` 登录成功后写入。

**读取时机**

页面初始化登录状态时读取。

调用需要鉴权的管理端接口时读取。

**移除时机**

用户退出登录时移除。

接口返回 `401` 表示登录过期或 token 无效时移除。

```js
localStorage.removeItem("token")
```

### 2.6 username

**含义**

`username` 表示当前登录管理员的用户名。

用于页面显示：

```text
欢迎，管理员用户名
```

**写入时机**

用户登录成功后写入：

```js
localStorage.setItem("username", username)
```

**读取时机**

页面初始化登录状态时读取。

用于显示当前登录用户名。

**移除时机**

用户点击退出登录时移除：

```js
localStorage.removeItem("username")
```

### 2.7 role

**含义**

`role` 表示当前登录管理员角色。

后端当前返回的角色值通常为：

```text
admin / manager / qc
```

**写入时机**

用户登录成功后写入：

```js
localStorage.setItem("role", data.role || "")
```

**读取时机**

后续可用于前端权限判断，例如控制按钮显示、限制普通管理员操作等。

**移除时机**

用户退出登录时移除。

接口返回 `401` 清理登录态时移除。

```js
localStorage.removeItem("role")
```

## 3. 公共请求模块中的 token

相关文件：

- `frontend/js/request.js`

### 3.1 token

**含义**

`token` 表示登录令牌，用于接口鉴权。

公共请求模块在请求非登录接口时，会尝试读取该值，并放入请求头：

```js
Authorization: Bearer token
```

**写入时机**

管理端登录接口调用成功后，`frontend/pages/admin.js` 会将后端返回的 `access_token` 写入 `localStorage`。

```js
localStorage.setItem("token", data.access_token)
```

**读取时机**

请求非登录接口时读取：

```js
localStorage.getItem("token")
```

如果 token 存在，则加入请求头。

**移除时机**

当接口返回 HTTP `401` 时，表示登录过期或 token 无效，代码会执行：

```js
localStorage.removeItem("token")
```

随后跳转到：

```text
/login.html
```

## 4. 总结

### 4.1 AR 界面存储项

| key | 用途 | 何时写入 | 何时移除 |
| --- | --- | --- | --- |
| `bookway_device_id` | 设备唯一标识，请求 AR 识别接口时作为 `X-Device-ID` 请求头 | AR 页面启动并调用 `getDeviceId()` 时，如果本地不存在则生成并写入 | 当前无主动移除逻辑 |

### 4.2 pages 管理界面存储项

| key | 用途 | 何时写入 | 何时移除 |
| --- | --- | --- | --- |
| `pendingBooks` | 历史遗留待审核书库模拟数据 | 待审核书库流程不再写入 | 待审核书库流程不再读取，也不主动移除历史遗留 key |
| `officialBooks` | 历史遗留正式书库模拟数据 | 正式书库创建、列表、编辑和删除流程不再写入 | 正式书库流程不再读取，也不主动移除历史遗留 key |
| `categories` | 历史遗留图书分类模拟数据 | 当前不再写入 | 当前不再读取，也不主动移除历史遗留 key |
| `adminUsers` | 历史遗留管理员模拟数据 | 当前不再写入 | 当前不再读取，也不主动移除历史遗留 key |
| `token` | 管理端接口鉴权令牌 | 管理员登录成功后写入 | 退出登录或接口返回 `401` 时移除 |
| `username` | 当前登录用户名 | 登录成功后写入 | 退出登录时移除 |
| `role` | 当前登录管理员角色 | 登录成功后写入 | 退出登录或接口返回 `401` 时移除 |

### 4.3 公共请求模块存储项

| key | 用途 | 何时写入 | 何时移除 |
| --- | --- | --- | --- |
| `token` | 接口鉴权令牌 | 管理端登录成功后写入 | 退出登录或接口返回 `401` 时移除 |

## 5. 注意事项

1. `localStorage` 数据长期保存在浏览器中，除非代码主动删除或用户清理浏览器缓存。
2. 当前管理页面中的图书、分类、管理员数据都是纯前端模拟数据，刷新页面不会丢失，但清理浏览器缓存后会恢复为默认初始化数据。
3. `adminUsers` 已不再作为管理员管理数据源；管理员信息由后端接口提供，前端只保存必要的登录态、用户名和角色。
4. `bookway_device_id` 当前没有退出或重置机制，如果需要重新生成设备 ID，需要增加清除逻辑。
5. 当前管理端登录已经改为保存 `token`，后续书籍、分类、管理员列表接口需要继续从本地模拟数据切换为后端接口数据。
