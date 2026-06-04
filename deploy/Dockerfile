
# --- 第一阶段：编译构建 ---
FROM ccr.ccs.tencentyun.com/bookway-studio/python:3.9-slim-bookworm AS builder-stage

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple

WORKDIR /build

# 换用清华源
RUN sed -i 's/deb.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources && \
    sed -i 's/security.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        python3-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
# 定义构建参数，设置默认值为 CPU 版本。这样在服务器或 CI/CD 环境直接 build 时，默认拉取轻量的 CPU 版。
ARG PADDLE_PKG="paddlepaddle<2.6.0"

# 先安装基础依赖，再安装动态指定的 Paddle 核心库
RUN pip install --default-timeout=1000 --user --no-warn-script-location -r requirements.txt && \
    pip install --default-timeout=1000 --user --no-warn-script-location "${PADDLE_PKG}" -f https://www.paddlepaddle.org.cn/whl/linux/mkl/avx/stable.html

# --- 第二阶段：运行阶段 ---
FROM ccr.ccs.tencentyun.com/bookway-studio/python:3.9-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ONNXRUNTIME_EXECUTION_MODE=CPU_FP32 \
    PATH="/root/.local/bin:${PATH}" \
    PYTHONPATH=/app/backend

WORKDIR /app

RUN sed -i 's/deb.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources && \
    sed -i 's/security.debian.org/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list.d/debian.sources && \
    apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libgomp1 \
        libsm6 \
        libxext6 \
        curl \
    && rm -rf /var/lib/apt/lists/*

# 从构建阶段拷贝已安装的库
COPY --from=builder-stage /root/.local /root/.local
ENV PATH="/root/.local/bin:${PATH}"
ENV PYTHONPATH=/app/backend

# 预创建日志目录并确保权限
RUN mkdir -p /app/logs && chmod 777 /app/logs

# 拷贝代码
COPY ./backend /app/backend

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]