# Bookway (书途) - AR 智能图书导引系统

**书途 (Bookway)** 是一款基于 **WebAR** 技术的图书馆视觉定位与导引辅助系统。它抛弃了传统的物理坐标数据库，通过实时计算机视觉技术（YOLOv8 + PaddleOCR）与大模型（混元 1.8B）语义对齐，在移动端浏览器实现“所见即所得”的 3D 导航体验。

## 核心特性

* **零安装成本**：基于 WebAR 架构，Android 用户无需下载 App，扫码即用。
* **实时视觉定位**：采用 YOLOv8-Nano 毫秒级锁定书脊，配合位姿平滑算法，解决 AR 箭头抖动问题。
* **三级检索机制**：SQL 精确匹配 + Levenshtein 模糊纠错 + 混元大模型语义确认，确保极高找书成功率。
* **2C4G 环境优化**：针对资源受限服务器，实施容器化部署、模型预加载及 Redis 指纹拦截策略。

## 技术栈

* **前端**：HTML5, JavaScript, AR.js, A-Frame, Canvas
* **后端**：FastAPI, Redis, MySQL
* **算法引擎**：ONNX Runtime (YOLOv8, PaddleOCR v4 Mobile)
* **大模型**：混元 1.8B 
* **基础设施**：Docker, Nginx

## 项目结构

```text
├── frontend/                # 前端 AR 与 UI 交互逻辑
├── backend/                 # FastAPI 业务逻辑与三级检索
├── algorithm/               # 视觉推理封装 (YOLO/OCR)
│   └── weights/             # 模型权重 (ONNX 格式)
├── deploy/                  # Docker 与 Nginx 部署配置
└── docs/                    # 概要/详细设计说明书及 API 规范
```

## 接口规范

本项目采用统一的 JSON 报文格式：

* **200**: 成功
* **1xxxx**: 业务逻辑异常（如 `10001 FRONT_QUALITY_LOW`）
* **3xxxx**: 算力/资源异常（如 `30001 LLM_SERVICE_BUSY`）

详情请参考：[详细接口规范说明文档](./详细接口规范说明文档.md)

## 任务协作流 (Gitee Issue Workflow)

为了确保 7 人团队高效协作，本项目严格执行 **Issue 驱动开发** 模式。禁止在没有对应 Issue 的情况下直接提交代码。

### 1. 任务领取流程 (Claiming)

1. **看板认领**：进入 Gitee 企业版项目的“看板”视图。
2. **分配任务**：
* 未指派的任务：开发者根据自身职责认领，将 Issue 的“负责人”设为自己。
* 指定任务：由组长指派给具体成员。


3. **状态变更**：认领后，将 Issue 状态由 `待处理 (Open)` 变更为 `进行中 (In Progress)`。

### 2. 分支命名规范

原则上禁止直接在 `master` 分支写代码。每个 Issue 对应一个临时分支：

* **新功能**：`feat/issue-ID` (例如：`feat/12`)
* **修复 Bug**：`fix/issue-ID` (例如：`fix/05`)
* **文档更新**：`docs/issue-ID`

### 3. 代码提交规范 (Commit Message)

所有 Commit 必须关联 Issue ID，以便在 Gitee 动态中自动追踪进度。

* **格式**：`类型: 简述描述 (#IssueID)`
* **示例**：
* `feat: 实现 YOLOv8 权重动态挂载 (#12)`
* `fix: 修复 2C4G 环境下内存溢出的异常 (#08)`
* `docs: 更新 README 协作规范 (#01)`



### 4. 提交与合并 (Pull Request)

1. **发起 PR**：开发完成后，在 Gitee 发起从 `feat/xx` 到 `master` 的 Pull Request。
2. **指派审核**：
* **审核人 (Reviewer)**：由组长进行代码质量把关。
* **测试人 (Tester)**：由质控（QC）在测试环境验证通过后勾选。


3. **合并关闭**：审核与测试通过后，PR 合并。在合并消息中输入 `close #IssueID`，系统将自动关闭该 Issue。

### 5. 成员角色权责 (Roles)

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
			"\"\"\"",
			"Copyright (C) ${CURRENT_YEAR} 书途视界 All Rights Reserved.",
			"",
			"@Project : 书途 (Bookway)",
			"@File    : ${RELATIVE_FILEPATH}",
			"@Author  : ${1:刘欣然}",
			"@Date    : ${CURRENT_YEAR}-${CURRENT_MONTH}-${CURRENT_DAY} ${CURRENT_HOUR}:${CURRENT_MINUTE}:${CURRENT_SECOND}",
			"@Desc    : ${2:在此处输入模块功能描述}",
			"\"\"\"",
			"$0"
		],
		"description": "生成带有版权声明和相对路径的软著规范文件头"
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

### 2. 使用说明

* **文件头注释**：新建 `.py` 文件后，在首行输入 `header` 并按 `Tab` 键，系统将自动填充文件名和当前日期。请务必填写 `Author` 与 `Desc`。
* **函数注释**：在定义函数后，输入 `fdoc` 并按 `Tab` 键，按提示填写参数与返回值说明。
