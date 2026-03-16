# --- 第一阶段：构建阶段 (Builder) ---
# 使用官方 slim 镜像，兼顾体积和环境完整性
FROM python:3.9-slim AS builder

# 设置构建环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

WORKDIR /build

# 安装编译依赖（如果 requirements 中包含需要编译的 C 扩展库，如 opencv 等）
# 这里的依赖在构建完成后会被丢弃，不占最终镜像空间
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# 先拷贝依赖文件，利用 Docker 层的缓存机制
# 只要 requirements.txt 不变，这一步就不会重新下载依赖
COPY requirements.txt .
RUN pip install --user --no-warn-script-location -r requirements.txt

# --- 第二阶段：运行阶段 (Runtime) ---
FROM python:3.9-slim

# 设置运行时环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # 强制使用 CPU 进行推理（适用于无 GPU 的轻量化服务器）
    ONNXRUNTIME_EXECUTION_MODE=CPU_FP32

WORKDIR /app

# 安装运行时必备的系统库（如 OpenCV 需要的 libglib2.0 等）
# 使用 headless 版本的 OpenCV 可以减少对 GUI 库的依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgl1-mesa-glx \
    && rm -rf /var/lib/apt/lists/*

# 从构建阶段拷贝已安装的 python 包
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# 拷贝后端代码
COPY ./backend /app/backend
# 拷贝算法权重路径（注意：建议通过 docker-compose 挂载，而不是直接打入镜像）
# COPY ./algorithm/weights /app/algorithm/weights 

# 创建非 root 用户运行，增强安全性
RUN useradd -m appuser && chown -R appuser /app
USER appuser

# 暴露 FastAPI 默认端口
EXPOSE 8000

# 健康检查：方便 Nginx 或容器管理工具监控服务状态
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 使用 uvicorn 启动，并根据 CPU 核心数调整 worker（2C4G 建议 1-2 个 worker）
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]