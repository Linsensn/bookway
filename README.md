# BookWay (书途) - AR 智能图书导引系统

**书途 (BookWay)** 是一款基于 **WebAR** 技术的图书馆视觉定位与导引辅助系统。它抛弃了传统的物理坐标数据库，通过实时计算机视觉技术（YOLOv8 + PaddleOCR）与大模型（混元 1.8B）语义对齐，在移动端浏览器实现“所见即所得”的 3D 导航体验。

## 核心特性

* **零安装成本**：基于 WebAR 架构，Android 用户无需下载 App，扫码即用。
* **实时视觉定位**：采用 YOLOv8-Nano 毫秒级锁定书脊，配合位姿平滑算法，解决 AR 箭头抖动问题。
* **三级检索机制**：SQL 精确匹配 + Levenshtein 模糊纠错 + 混元大模型语义确认，确保极高找书成功率。
* **2C4G 环境优化**：针对资源受限服务器，实施容器化部署、模型预加载及 Redis 指纹拦截策略。

## 技术栈

* **前端**：HTML5, JavaScript, AR.js, A-Frame, Canvas
* **后端**：FastAPI, Redis, MySQL, SQLAlchemy
* **算法引擎**：ONNX Runtime (YOLOv8, PaddleOCR v4 Mobile)
* **大模型**：混元 1.8B 
* **基础设施**：Docker, Nginx

## 项目结构

本项目后端采用标准的企业级分层架构（Layered Architecture），旨在实现高内聚、低耦合的代码组织形式。通过将路由分发、业务逻辑、数据访问严格隔离，保障了系统的可扩展性与团队协作的规范性。

```text
BookWay/
├── algorithm/            # 算法模型层：集中管理 YOLO 定位、PaddleOCR 识别等深度学习模型的权重文件及核心推理脚本。
├── deploy/               # 运维部署层：存放 Dockerfile、Nginx 配置及 HTTPS 证书等容器化与云端部署所需文件。
├── frontend/             # 前端表现层：存放构建的 WebAR 交互系统源码，与后端环境完全解耦。
└── backend/              # 后端服务层：基于 FastAPI 框架构建的核心接口服务。
    ├── app/
    │   └── main.py       # 应用主入口：作为全局枢纽，仅负责生命周期管理（模型加载/显存释放）、中间件挂载及全局异常拦截，严禁耦合具体业务逻辑。
    ├── routers/          # 路由控制层：负责定义 HTTP API 端点，接收前端请求并进行路由分发，将任务交由底层业务模块处理。
    ├── crud/             # 数据访问层：全称 Create, Read, Update, Delete。封装所有与 MySQL 数据库交互的底层操作，隔离数据持久化逻辑。
    ├── models/           # 数据模型层：基于 SQLAlchemy 定义的 ORM 实体数据类，作为单一数据源映射并生成底层数据库表结构。
    ├── schemas/          # 数据契约层：基于 Pydantic 定义的数据模型。负责前端入参的合法性校验（如类型、范围验证）及响应数据的序列化规范。
    ├── config/           # 全局配置中心：集中管理环境变量、数据库连接池配置、模型 API 密钥及全局状态（State）。
    └── utils/            # 通用工具层：存放跨模块复用的公共方法，例如依赖注入函数、时间格式化工具等。
```

## 接口规范

本项目采用统一的 JSON 报文格式：

* **200**: 成功
* **1xxxx**: 业务逻辑异常（如 `10001 FRONT_QUALITY_LOW`）
* **3xxxx**: 算力/资源异常（如 `30001 LLM_SERVICE_BUSY`）

## 核心文档与资料指引
为了确保团队 7 人开发步调一致、降低沟通成本，请在开始编写代码或环境配置前，务必深度阅读以下工程规范与指引：

### 1. 项目管理与协作流程
本模块规定了团队的研发节奏、代码流转及代码合并的质量门禁。

  * **[项目开发五阶段计划](./docs/项目开发五阶段计划.md)**：项目全局时间表与里程碑，记录了完整的五阶段开发任务拆解。
  * **[基础开发流程](./docs/基础开发流程.md)**：团队日常代码提交、分支管理等基础研发工作流说明。
  * **[质控本地验收流程](./docs/质控本地验收流程.md)**：PR 合并前的质量门禁要求，说明如何真机联调验证与环境隔离测试。

### 2. 核心技术与开发规约
本模块是前后端与底层数据库开发的\*\*“红线标准”\*\*，所有代码实现必须以此为准。

  * **[接口与状态码规范](./docs/详细接口规范说明文档.md)**：前后端对接的**唯一准则**。涵盖了从 `1xxxx` (视觉异常) 到 `3xxxx` (算力熔断) 的完整业务逻辑与错误处理机制。
  * **[数据库开发指南](./docs/数据库开发指南.md)**：底层数据流转规约。详细说明 Code-First 开发模式，**严禁手动通过 SQL 修改表结构**，所有变更必须统一使用 Alembic 进行脚本迁移。
  * **[前端响应式规范](./docs/前端响应式与AR视口适配规范.md)**：大前端视觉标准。针对移动端 WebAR 的视口保护、刘海屏适配及相机防畸变处理的硬性编码要求。

### 3. AI 模型与算法资源

本模块包含支撑“书途”视觉引擎的核心大文件资源（已托管至云盘）。

  * **[YOLO 权重文件下载，名字：yolov8n-title-bookway.onnx](https://pan.baidu.com/s/1KxCHKczf18OixECZ18brCg?pwd=jthv)**（提取码：`jthv`）
    > **环境配置必做**：请下载最新的 ONNX 模型文件，并手动将其放置于 `backend\algorithm\weights\yolov8n` 目录下。若遗漏此步，本地启动测试时将触发 `FileNotFoundError` 报错。
  * **[YOLO 训练数据集下载，名字：split_title_yolo_data.zip](https://pan.baidu.com/s/12aTXRGzGF7r3RiD-5bSS_A?pwd=td6d)**（提取码：`td6d`）
    > **数据研究支撑**：包含最新的书脊书名目标检测标注数据。仅在需本地重新训练模型或进行精度指标（mAP）评估时下载使用。
  * **[OCR(仅REC) 权重文件下载，名字：ppocr_mobilev4_rec_book_title_v2.zip](https://pan.baidu.com/s/1LbIIpIiEO29h-hhA8fp51Q?pwd=x6cg)**（提取码：`x6cg`）
    > **环境配置必做**：请下载最新的模型文件压缩包，解压后把三个文件手动将其放置于 `backend\algorithm\weights\paddle_ocr` 目录下。若遗漏此步，本地启动测试时将触发 `FileNotFoundError` 报错
  * **[OCR 训练数据集下载，名字：rec_data.zip](https://pan.baidu.com/s/1FpN2Y-gb3Cr0uwqG_KLl6w?pwd=yws8)**（ 提取码:`yws8`）
    > **数据研究支撑**：包含最新的书脊书名标注数据。仅在需本地重新训练模型或进行精度指标（mAP）评估时下载使用。

## 任务协作流

为了确保 7 人团队高效协作，本项目严格执行 **Issue 驱动开发** 模式。禁止在没有对应 Issue 的情况下直接提交代码。

### 1. 任务领取流程

1. **看板认领**：进入 Gitee 企业版项目的“看板”视图。
2. **分配任务**：
* 未指派的任务：开发者根据自身职责认领，将 Issue 的“负责人”设为自己。
* 指定任务：由组长指派给具体成员。


1. **状态变更**：认领后，将 Issue 状态由 `待处理` 变更为 `进行中 (In `。

### 2. 分支命名规范

原则上禁止直接在 `master` 分支写代码。每个 Issue 对应一个临时分支：

* **新功能**：`feat/back-issue-ID` (例如：`feat/12`)
* **修复 Bug**：`fix/front-issue-ID` (例如：`fix/05`)
* **文档更新**：`docs/back-issue-ID`

### 3. 代码提交规范

所有 Commit 必须关联 Issue ID，以便在 Gitee 动态中自动追踪进度。

* **格式**：`类型: 简述描述 (#IssueID)`
* **示例**：
* `feat: 实现 YOLOv8 权重动态挂载 (#12)`
* `fix: 修复 2C4G 环境下内存溢出的异常 (#08)`
* `docs: 更新 README 协作规范 (#01)`



### 4. 提交与合并

1. **发起 PR**：开发完成后，在 Gitee 发起从 `feat/xx` 到 `master` 的 Pull Request。
2. **指派审核**：
* **审核人 (Reviewer)**：由组长进行代码质量把关。
* **测试人 (Tester)**：由质控（QC）在测试环境验证通过后勾选。


3. **合并关闭**：审核与测试通过后，PR 合并。在合并消息中输入 `close #IssueID`，系统将自动关闭该 Issue。

### 5. 成员角色权责

| 角色               | 权限   | 核心职责                                                |
| ------------------ | ------ | ------------------------------------------------------- |
| **组长 (Leader)**  | 管理员 | 架构设计、Issue 分配、代码 Final Review、生产环境部署。 |
| **开发 (Dev)**     | 开发者 | 领取 Issue、按规范编写代码及注释、发起 PR。             |
| **质控 (QC)**      | 报告者 | 发现并提交 `Bug` 类型 Issue、对 PR 进行功能验收测试。   |
| **经理 (Manager)** | 观察者 | 通过看板查看 Issue 完成百分比，把控项目总体周期。       |

## 开发规范与环境自动化

为了保证“书途 (Bookway)”项目的代码专业性及后续**软件著作权**申请的合规性，全体成员（包含开发与质控）必须配置 VS Code 代码片段模板。

### 1. 配置 VS Code User Snippets

请按照以下步骤配置 Python 注释模板：

1. 在 VS Code 中按下 `Ctrl+Shift+P` (macOS: `Cmd+Shift+P`)。
2. 搜索并选择 **“代码片段：配置代码片段 (Configure Snippets)”**。
3. 在搜索框输入 `python` 并打开 `python.json`。
4. 将以下 JSON 配置粘贴到大括号 `{}` 内：

```json
{
  "File Header": {
      "prefix": "header",
      "body": [
         "r\"\"\"",
         "Copyright (C) ${CURRENT_YEAR} 书途视界 All Rights Reserved.",
         "",
         "@Project : 书途 (BookWay)",
         "@File    : ${RELATIVE_FILEPATH}",
         "@Author  : ${1:刘欣然}",
         "@Date    : ${CURRENT_YEAR}-${CURRENT_MONTH}-${CURRENT_DATE} ${CURRENT_HOUR}:${CURRENT_MINUTE}:${CURRENT_SECOND}",
         "@Desc    : ${2:在此处输入模块功能描述}",
         "\"\"\"",
         "$0"
      ],
      "description": "生成带有版权声明的软著规范文件头"
   },
   "Function Docstring": {
      "prefix": "fdoc",
      "body": [
         "\"\"\"",
         "${1:简述函数核心业务逻辑}",
         "",
         "Args:",
         "    ${2:param1} (${3:type}): ${4:参数描述及业务约束}",
         "",
         "Returns:",
         "    ${5:type}: ${6:返回数据结构或业务含义}",
         "",
         "Raises:",
         "    ${7:CustomAPIException}: ${8:当触发特定状态码(如 30001)时抛出}",
         "\"\"\"",
         "$0"
      ],
      "description": "生成包含异常抛出说明的函数级文档注释"
   }
}

```
5. 在搜索框输入 `java` 并打开 `JavaScript.json`。
6. 将以下 JSON 配置粘贴到大括号 `{}` 内：
```JavaScript

{
    "Java File Header": {
        "prefix": "header",
        "body": [
            "/**",
            " * Copyright (C) ${CURRENT_YEAR} 书途视界 All Rights Reserved.",
            " *",
            " * @Project : 书途 (BookWay)",
            " * @File    : ${RELATIVE_FILEPATH}",
            " * @Author  : ${1:刘欣然}",
            " * @Date    : ${CURRENT_YEAR}-${CURRENT_MONTH}-${CURRENT_DATE} ${CURRENT_HOUR}:${CURRENT_MINUTE}:${CURRENT_SECOND}",
            " * @Desc    : ${2:在此处输入模块功能描述}",
            " */",
            "$0"
        ],
        "description": "生成带有版权声明的 Java 软著规范文件头"
    },
    "Java Function Docstring": {
        "prefix": "fdoc",
        "body": [
            "/**",
            " * ${1:简述方法核心业务逻辑}",
            " *",
            " * @param ${2:paramName} ${3:参数描述及业务约束}",
            " * @return ${4:返回数据结构或业务含义}",
            " * @throws ${5:CustomException} ${6:当触发特定状态码时抛出}",
            " */",
            "$0"
        ],
        "description": "生成标准的 Javadoc 方法注释"
    }
}
```
7. 在搜索框输入 `css` 并打开 `css.json`。
8. 将以下 JSON 配置粘贴到大括号 `{}` 内：
```css
{
   "CSS File Header": {
       "prefix": "header",
        "body": [
            "/*",
            " * Copyright (C) ${CURRENT_YEAR} 书途视界 All Rights Reserved.",
            " *",
            " * @Project : 书途 (BookWay)",
            " * @File    : ${RELATIVE_FILEPATH}",
            " * @Author  : ${1:刘欣然}",
            " * @Date    : ${CURRENT_YEAR}-${CURRENT_MONTH}-${CURRENT_DATE} ${CURRENT_HOUR}:${CURRENT_MINUTE}:${CURRENT_SECOND}",
            " * @Desc    : ${2:在此处输入样式表功能描述}",
            " */",
            "$0"
        ],
        "description": "生成带有版权声明的 CSS 软著规范文件头"
    },
    "CSS Section Comment": {
        "prefix": "fdoc",
        "body": [
            "/* ",
            " * @Section : ${1:模块名称 (例如：AR悬浮窗样式)}",
            " * @Desc    : ${2:简述该区域的样式作用范围}",
            " */",
            "$0"
        ],
        "description": "生成标准的 CSS 样式区块隔离注释"
   }
}
```
9. 在搜索框输入 `html` 并打开 `html.json`。
10. 将以下 JSON 配置粘贴到大括号 `{}` 内：
```html
{
    "HTML File Header": {
        "prefix": "header",
        "body": [
            "<!--",
            "Copyright (C) ${CURRENT_YEAR} 书途视界 All Rights Reserved.",
            "",
            "@Project : 书途 (BookWay)",
            "@File    : ${RELATIVE_FILEPATH}",
            "@Author  : ${1:刘欣然}",
            "@Date    : ${CURRENT_YEAR}-${CURRENT_MONTH}-${CURRENT_DATE} ${CURRENT_HOUR}:${CURRENT_MINUTE}:${CURRENT_SECOND}",
            "@Desc    : ${2:在此处输入模块功能描述}",
            "-->",
            "$0"
        ],
        "description": "生成带有版权声明的 HTML 软著规范文件头"
    },
    "HTML Section Comment": {
        "prefix": "fdoc",
        "body": [
            "<!--",
            "@Section : ${1:区块名称}",
            "@Usage   : ${2:用途描述}",
            "@Notes   : ${3:备注说明}",
            "-->",
            "$0"
        ],
        "description": "生成标准的 HTML 页面区块隔离注释"
    }
}
```
### 2. 使用说明

* **文件头注释**：新建 `.py` 文件后，在首行输入 `header` 并按 `Tab` 键，系统将自动填充文件名和当前日期。请务必填写 `Author` 与 `Desc`。
* **函数注释**：在定义函数后，输入 `fdoc` 并按 `Tab` 键，按提示填写参数与返回值说明。
