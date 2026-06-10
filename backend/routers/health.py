r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\health.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:28:23
@Desc    : 系统健康检查路由模块，定义 /health 接口用于综合评估核心组件就绪情况。
"""

import time
from fastapi import APIRouter, Response, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

from utils.response import success
from schemas.common import ResponseModel
from config.logger_config import logger
from config.state import MODEL_STATUS
from utils.deps import get_db
from config.settings import settings

# 声明一个路由实例
router = APIRouter(tags=["基础设施"])

@router.get("/health", summary="系统健康检查", response_model=ResponseModel[dict])
async def health_check(response: Response, db: Session = Depends(get_db)):
    """
    执行深度系统健康检查与依赖状态嗅探。
    综合评估 FastAPI 主干路由、YOLO 视觉模型、PaddleOCR 文本识别模型、LLM 语义模型以及 MySQL 数据库的就绪情况。
    若核心组件未就绪，则主动降级返回 503。
    
    Args:
        response (Response): FastAPI 注入的响应对象，用于动态修改 HTTP 状态码。
        db (Session): 通过 get_db 依赖注入的数据库连接会话。
    
    Returns:
        dict: 包含整体可用性(status)、时间戳(timestamp)及各子组件状态(components)的数据字典。
    """

    required_models = ["yolo", "ocr"]
    if settings.LLM_ENABLED:
        required_models.append("llm")

    not_ready = [m for m in required_models if not MODEL_STATUS.get(m, False)]
    models_ready = len(not_ready) == 0

    if not models_ready:
        logger.warning(f"系统健康检查未通过：必选模型 {not_ready} 仍在初始化中或加载失败")
    
    # 检查数据库连通性
    db_status = "down"
    try:
        db.execute(text("SELECT 1"))
        db_status = "up"
    except Exception as e:
        print(f"数据库探活失败，原因： {e}")
        # 使用 logger.exception 会自动捕获并记录完整的错误堆栈
        logger.exception(f"数据库探活失败，原因：{e}") 
        db_status = "error"

    # 综合判断
    is_ready = models_ready and (db_status == "up")
    
    health_data = {
        "status": "ready" if is_ready else "initializing_or_error",
        "timestamp": time.time(),
        "version": "v0.1.0-alpha",
        "components": {
            "api": "up",
            "database": db_status,
            "models": MODEL_STATUS
        }
    }

    # 根据状态动态返回响应
    if not is_ready:
        # 探活失败记录一次警告
        logger.error("Health Check Failed: 系统核心组件异常，已返回 503")
        # 探活失败，明确返回 success=False 和 503 状态码
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=jsonable_encoder({
                "code": 50300,
                "success": False,
                "message": "系统初始化中或核心组件异常",
                "data": health_data
            })
        )
        
    # 探活成功，继续使用快捷函数
    return success(data=health_data, message="系统运转良好")