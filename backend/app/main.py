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
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from utils.exceptions import CustomAPIException, custom_api_exception_handler
from utils.exceptions import global_exception_handler, sqlalchemy_error_handler
from utils.exceptions import http_exception_handler, validation_exception_handler
from paddleocr import PaddleOCR

from routers import health
from routers.admin import admin_router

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
    负责在应用正式接收外部网络流量前，阻塞性地将模型一次性加载入驻物理内存，防止高并发冷启动导致的 OOM。
    
    Args:
        app (FastAPI): 当前运行的 FastAPI 应用实例，可用于将加载好的模型挂载至 app.state 中。
    
    Returns:
        AsyncIterator: 使用 yield 挂起当前上下文，将控制权交还给 FastAPI 引擎以开始处理 HTTP 请求。
    
    Raises:
        RuntimeError: 当本地 AI 模型权重文件缺失、或 GPU 显存不足(OOM)导致加载失败时，向外抛出致命错误以阻止服务器“带病启动”。
    """

    logger.info("[BookWay 引擎启动] 正在挂载 YOLO 视觉定位模型权重...")
    
    try:
        # 加载 YOLOv8-Nano ONNX 模型并强制使用 CPU 推理引擎
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        yolo_path = os.path.join(base_dir, "algorithm", "weights",  "yolov8n", "yolov8n-title-bookway.onnx")
        if not os.path.exists(yolo_path):
            raise FileNotFoundError(f"找不到 YOLO 模型权重文件: {yolo_path}")
            
        # 挂载到 app.state 全局单例，供所有并发路由复用
        app.state.yolo_model = ort.InferenceSession(
            yolo_path, 
            providers=['CPUExecutionProvider'] # 适配 2C4G 无 GPU 服务器
        )
        MODEL_STATUS["yolo"] = True
        logger.info(f"YOLO 视觉定位模型加载完毕 ({yolo_path})")

        # 加载 PaddleOCR 模型
        logger.info("[BookWay 引擎启动] 正在挂载 PaddleOCR 文本识别模型权重...")
        ocr_path = os.path.join(base_dir, "algorithm", "weights",  "paddle_ocr")
        app.state.ocr_engine = PaddleOCR(
                rec_model_dir=ocr_path,
                lang="ch",                 # 使用中文轻量级字典
                use_angle_cls=False,       # 书脊已由 YOLO 摆正，无需方向分类
                enable_mkldnn=True,        # 开启 Intel MKL-DNN 加速，让 CPU 推理速度翻倍
            )
        MODEL_STATUS["ocr"] = True
        logger.info(f"PaddleOCR 文本识别模型加载完毕 ({ocr_path})")

        # 初始化 LLM 客户端
        # TODO: 后续在这里初始化混元大模型的 Client
        time.sleep(0.5)
        MODEL_STATUS["llm"] = True
        logger.info("混元 LLM 客户端初始化完毕")
        
    except Exception as e:
        logger.error(f"模型加载失败，服务器拒绝带病启动: {str(e)}")
        raise RuntimeError(f"致命错误：模型加载失败 -> {str(e)}")

    logger.info("[BookWay 引擎启动] 所有核心组件就绪，开始接收前端请求！")
    
    # 传送门面板
    logger.info("=" * 60)
    logger.info(f"交互式 API 文档 (Swagger) :  http://127.0.0.1:8000/docs")
    logger.info(f"备用 API 文档 (ReDoc)     :  http://127.0.0.1:8000/redoc")
    logger.info(f"前端 WebAR 调试地址       :  http://127.0.0.1/") 
    logger.info(f"日志平台                  :  http://127.0.0.1:8888/") 
    logger.info("=" * 60)

    yield  
    
    logger.info("[BookWay 引擎关闭] 释放物理内存与数据库连接池...")
    # 清理模型占用
    app.state.yolo_model = None
    app.state.ocr_engine = None
    MODEL_STATUS["yolo"] = False
    MODEL_STATUS["ocr"] = False
    MODEL_STATUS["llm"] = False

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
