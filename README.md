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

详情请参考：[接口状态规范说明文档]
## 协作规范

1. **Git 提交**：遵循 `feat:`, `fix:`, `docs:`, `perf:` 前缀规范。
2. **代码风格**：Python 遵循 PEP8，JS 遵循 ESLint 标准。
3. **合并请求**：所有代码必须通过组长 Review 后方可合并至 `main` 分支。