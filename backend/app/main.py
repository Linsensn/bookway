r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\app\main.py
@Author  : 刘欣然
@Date    : 2026-03-21 18:04:13
@Desc    : FastAPI 应用主入口，整合 Lifespan 模型加载、路由分发与全局异常拦截
"""

import time
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
import onnxruntime as ort
import logging
from config.settings import settings
from config.logger_config import setup_logger
from config.state import MODEL_STATUS
from config.database import SessionLocal
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from fastapi.staticfiles import StaticFiles
from utils.exceptions import CustomAPIException, custom_api_exception_handler
from utils.exceptions import global_exception_handler, sqlalchemy_error_handler
from utils.exceptions import http_exception_handler, validation_exception_handler
from paddleocr import PaddleOCR
from routers import health
from routers.admin import admin_router
from redis.asyncio import Redis
from crud.crud_book import get_all_books_basic_info

# 初始化并获取 logger 实例
logger = setup_logger()
# 屏蔽 PaddleOCR 的内部 Debug/Info 日志，只放行 Error 级别
logging.getLogger("ppocr").setLevel(logging.ERROR)
is_prod = settings.ENVIRONMENT == "production"

# 生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    管理 FastAPI 全局应用生命周期的异步上下文管理器。
    负责在应用正式接收外部网络流量前，阻塞性地加载并校验所有 AI 模型。
    双引擎架构：YOLO 统一使用 ONNX；OCR 根据硬件动态加载 Paddle原生 (GPU) 或 ONNX (CPU)。
    
    Args:
        app (FastAPI): 当前运行的 FastAPI 应用实例，可用于将加载好的模型挂载至 app.state 中。
    
    Returns:
        AsyncIterator: 使用 yield 挂起当前上下文，将控制权交还给 FastAPI 引擎以开始处理 HTTP 请求。
    
    Raises:
        RuntimeError: 当本地 AI 模型权重文件缺失、或 GPU 显存不足(OOM)导致加载失败时，向外抛出致命错误以阻止服务器“带病启动”。
    """
   
    logger.info("=" * 60)
    logger.info("[BookWay 引擎启动] 正在进行硬件感知与模型挂载...")

    # 启动时加载所有书目到内存
    db = SessionLocal()
    try:
        all_books = get_all_books_basic_info(db)
        # 提取出干净的 title 列表，存入全局状态
        app.state.book_candidates = [b[1] for b in all_books]
        logger.info(f">> 成功将 {len(app.state.book_candidates)} 本书目加载至内存")
    finally:
        db.close()
    
    # 硬件策略感知
    USE_GPU = settings.USE_GPU
    if USE_GPU:
        logger.info(">> 环境策略：[GPU 高性能模式] 准备唤醒 CUDA 算力！")
        yolo_providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
    else:
        logger.info(">> 环境策略：[CPU 轻量化模式] 启用纯 CPU 执行引擎。")
        yolo_providers = ['CPUExecutionProvider']

    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # 挂载 YOLOv8-Nano (统一 ONNX Runtime)
        yolo_path = os.path.join(base_dir, "algorithm", "weights", "yolov8n", "yolov8n-title-bookway.onnx")
        if not os.path.exists(yolo_path):
            raise FileNotFoundError(f"找不到 YOLO 模型权重文件: {yolo_path}")
            
        app.state.yolo_model = ort.InferenceSession(yolo_path, providers=yolo_providers)
        MODEL_STATUS["yolo"] = True
        logger.info(f">> YOLO 视觉引擎挂载完毕 (ONNX -> {'GPU' if USE_GPU else 'CPU'})")

        # 挂载 OCR 共有字典
        dict_path = os.path.join(base_dir, "algorithm", "weights", "paddle_ocr", "ppocr_keys_v1.txt")
        if not os.path.exists(dict_path):
            raise FileNotFoundError(f"找不到 OCR 字典文件: {dict_path}")
            
        with open(dict_path, 'r', encoding='utf-8') as f:
            app.state.ocr_char_list = ["<blank>"] + [line.strip("\n") for line in f.readlines()] + [" "]

        # 挂载 OCR 核心引擎
        if USE_GPU:
            # GPU 方案：调用 PaddlePaddle 原生 Inference 引擎
            logger.info(">> 正在组装 OCR 引擎：原生 Paddle Inference (GPU 专项加速)...")
            
            model_dir = os.path.join(base_dir, "algorithm", "weights", "paddle_ocr", "ppocr_mobilev4_rec_book_title_v3")

            app.state.ocr_engine = PaddleOCR(
                rec_model_dir=model_dir,
                lang="ch",                 # 使用中文轻量级字典
                use_angle_cls=False,       # 书脊已由 YOLO 摆正，无需方向分类
                enable_mkldnn=True,        # 开启 Intel MKL-DNN 加速，让 CPU 推理速度翻倍
            )

            MODEL_STATUS["ocr"] = True
            logger.info(">> OCR 模型挂载完毕 (原生 Paddle Inference -> GPU)")
            
        else:
            # CPU 方案：调用轻量化 ONNX Runtime
            logger.info(">> 正在组装 OCR 引擎：轻量化 ONNX Runtime (CPU 内存保护)...")
            ocr_model_path = os.path.join(base_dir, "algorithm", "weights", "paddle_ocr", "ppocr_v4_rec_fp32.onnx")
            
            if not os.path.exists(ocr_model_path):
                raise FileNotFoundError(f"未找到 OCR ONNX 权重，请检查路径: {ocr_model_path}")
                
            sess_options = ort.SessionOptions()
            sess_options.intra_op_num_threads = settings.P_NUM_THREADS  # 根据 CPU 核心数限制计算线程，防止过载
            sess_options.inter_op_num_threads = 1
            
            app.state.ocr_engine_type = "onnx"
            app.state.ocr_session = ort.InferenceSession(ocr_model_path, sess_options=sess_options, providers=['CPUExecutionProvider'])
            MODEL_STATUS["ocr"] = True
            logger.info(">> OCR 模型挂载完毕 (ONNX Runtime -> CPU)")

        # 初始化 LLM 客户端
        if settings.LLM_ENABLED:
            if not settings.LLM_API_KEY:
                raise RuntimeError("大模型已启用，但缺少 LLM_API_KEY 环境变量")
            
            from utils.llm_engine import LLMEngine
            app.state.llm_engine = LLMEngine()
            
            MODEL_STATUS["llm"] = True
            logger.info(">> 混元/通用大模型 LLM 引擎挂载完毕")
        else:
            logger.info(">> LLM 大模型增强功能未启用 (LLM_ENABLED=false)")

        logger.info(">> 正在建立 Redis 缓存高速通道...")
        app.state.redis = Redis(
            host=settings.REDIS_HOST, 
            port=settings.REDIS_PORT, 
            db=settings.REDIS_DB, 
            decode_responses=True
        )
        # 测试一下连通性
        await app.state.redis.ping()
        logger.info(f">> Redis 缓存已就绪 (Host: {settings.REDIS_HOST}:{settings.REDIS_PORT})")

    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"致命错误：AI 模型组件加载失败，服务器拒绝带病启动！")
        logger.error(f"详细原因: {str(e)}")
        logger.error("=" * 60)
        raise RuntimeError(f"模型挂载异常: {str(e)}")

    logger.info("[BookWay 引擎启动] 所有核心计算组件已就绪，开始放行网络请求！")
    
    # 打印传送门面板
    logger.info("=" * 60)
    logger.info(f"交互式 API 文档 (Swagger) :  http://127.0.0.1:8000/docs")
    logger.info(f"备用 API 文档 (ReDoc)     :  http://127.0.0.1:8000/redoc")
    logger.info(f"系统当前运行环境          :  {settings.ENVIRONMENT.upper()}") 
    logger.info(f"前端 WebAR 调试地址       :  http://127.0.0.1/") 
    logger.info(f"日志平台                  :  http://127.0.0.1:8888/") 
    logger.info("=" * 60)

    # 挂起上下文，移交控制权给 HTTP / WebSocket 路由分发器
    yield  
    
    logger.info("[BookWay 引擎关闭] 拦截关闭信号，正在安全释放物理内存/显存...")
    app.state.yolo_model = None
    app.state.ocr_session = None
    MODEL_STATUS["yolo"] = False
    MODEL_STATUS["ocr"] = False
    MODEL_STATUS["llm"] = False
    app.state.book_candidates.clear()
    logger.info(">> 资源释放完毕，服务安全停止。")

# 初始化 FastAPI 实例
app = FastAPI(
    title="BookWay API",
    description="书途 AR 智能导引系统后端核心接口总线",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    debug=settings.DEBUG
)

# 根据环境动态配置 CORS 白名单
if settings.DEBUG:
    origins = ["*"]  # 开发环境：允许所有跨域，方便本地联调
else:
    origins = [
        "https://bookway.xyz",
        "https://www.bookway.xyz"
    ]  # 生产环境：只允许前端域名访问

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载自定义业务异常拦截器
app.add_exception_handler(CustomAPIException, custom_api_exception_handler)
# 挂载 HTTPException 拦截器
app.add_exception_handler(HTTPException, http_exception_handler)
# 挂载 SQLAlchemy 异常拦截器
app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
# 挂载请求验证异常拦截器
app.add_exception_handler(RequestValidationError, validation_exception_handler)
# 挂载全局兜底异常拦截器
app.add_exception_handler(Exception, global_exception_handler)

# 挂载所有业务路由
app.include_router(health.router, prefix="/api/v1")
from routers.admin import admin_router
app.include_router(admin_router, prefix="/api/v1/admin")
from routers.cv import cv_router
app.include_router(cv_router, prefix="/api/v1/cv")
from routers.llm import llm_router
app.include_router(llm_router, prefix="/api/v1/llm")
from routers.device import device_router
app.include_router(device_router, prefix="/api/v1/device")

# 挂载静态文件目录，允许前端直接访问图片
os.makedirs("uploads/books/covers", exist_ok=True)
os.makedirs("uploads/pending_books/covers", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
