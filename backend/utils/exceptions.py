r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\exceptions.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:47:46
@Desc    : 全局异常处理与状态码字典模块。集中定义业务状态码枚举、自定义业务异常类，并提供 FastAPI 全局异常拦截器，确保所有报错均以标准 JSON 契约返回。
"""

import traceback
from enum import Enum
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from config.settings import settings

# 状态码字典枚举
class ErrorCode(int, Enum):
    """
    业务与系统异常状态码字典。
    
    Attributes:
        FRONT_QUALITY_LOW (int): 10001, 前端图像质量过低。
        YOLO_CONF_TOO_LOW (int): 10002, 视觉模型置信度过低，需靠近拍摄。
        WEAK_FEATURE_WARN (int): 10003, 弱特征警告，正在降级识别。
        OCR_TEXT_EMPTY (int): 10004, OCR 未提取到有效文字。
        BOOK_NOT_FOUND (int): 10005, 三级检索均未命中目标。
        PARAM_INVALID (int): 20001, 客户端传参格式错误。
        PAYLOAD_TOO_LARGE (int): 20002, 上传图像二进制流体积过大。
        METHOD_NOT_ALLOW (int): 20003, HTTP 请求方法不支持。
        LLM_RECOMMEND_BUSY (int): 30001, 大模型个性化推荐服务资源繁忙。
        LLM_VALIDATION_FAILED (int): 30002, 大模型语义校验熔断失效。
        CONCURRENCY_LIMIT (int): 30003, 系统并发限流。
        ALGORITHM_TIMEOUT_1 (int): 30004, 算法单次识别超时。
        ALGORITHM_TIMEOUT_2 (int): 30005, 算法重试超时，建议降级。
        SYS_RES_EXHAUSTED (int): 30006, 服务器物理资源耗尽，触发自保。
    """
    FRONT_QUALITY_LOW = 10001
    YOLO_CONF_TOO_LOW = 10002
    WEAK_FEATURE_WARN = 10003
    OCR_TEXT_EMPTY = 10004
    BOOK_NOT_FOUND = 10005
    
    PARAM_INVALID = 20001
    PAYLOAD_TOO_LARGE = 20002
    METHOD_NOT_ALLOW = 20003
    
    LLM_RECOMMEND_BUSY = 30001
    LLM_VALIDATION_FAILED = 30002
    CONCURRENCY_LIMIT = 30003
    ALGORITHM_TIMEOUT_1 = 30004
    ALGORITHM_TIMEOUT_2 = 30005
    SYS_RES_EXHAUSTED = 30006

ERROR_MESSAGES = {
    ErrorCode.FRONT_QUALITY_LOW: "请补光或保持镜头稳定",
    ErrorCode.YOLO_CONF_TOO_LOW: "请靠近书脊拍摄",
    ErrorCode.WEAK_FEATURE_WARN: "正在努力识别，请保持稳定",
    ErrorCode.OCR_TEXT_EMPTY: "未提取到有效文字",
    ErrorCode.BOOK_NOT_FOUND: "未找到目标书籍，请更换区域",
    
    ErrorCode.PARAM_INVALID: "传参格式错误",
    ErrorCode.PAYLOAD_TOO_LARGE: "上传图像体积过大",
    ErrorCode.METHOD_NOT_ALLOW: "请求方法不支持",
    
    ErrorCode.LLM_RECOMMEND_BUSY: "推荐服务暂不可用",
    ErrorCode.LLM_VALIDATION_FAILED: "大模型语义校验失效",
    ErrorCode.CONCURRENCY_LIMIT: "当前请求人数较多，请稍候",
    ErrorCode.ALGORITHM_TIMEOUT_1: "识别超时，正在发起重试",
    ErrorCode.ALGORITHM_TIMEOUT_2: "识别困难，尝试降级识别",
    ErrorCode.SYS_RES_EXHAUSTED: "服务器正忙，请稍后重试"
}

# 自定义业务异常类
class CustomAPIException(Exception):
    """
    业务逻辑中主动触发的异常容器。
    在路由处理或底层业务链路中，当判定当前流程无法继续（如校验失败、模型限流）时，实例化该类并抛出，交由 custom_api_exception_handler 统一捕获处理。
    
    Attributes:
        code (int): 业务状态码，必须从 ErrorCode 枚举中获取。
        message (str): 面向前端用户的脱敏提示信息。
        data (Any): 附加的业务数据，默认为空字典。
    """
    def __init__(self, code: ErrorCode, message: str = None, data: any = None):
        # 兼容处理：获取枚举的实际整数值
        self.code = code.value if isinstance(code, Enum) else code
        
        # 如果没有手动传入 message，就去 ERROR_MESSAGES 字典里查
        # 如果连字典里都没配置，就给一个兜底的 "未知业务错误"
        self.message = message or ERROR_MESSAGES.get(code, "未知业务错误")
        
        self.data = data if data is not None else {}

#  拦截器集合
async def custom_api_exception_handler(request: Request, exc: CustomAPIException):
    """
    拦截主动抛出的业务级异常，并封装为标准响应契约。
    
    Args:
        request (Request): 触发异常的原始 HTTP 请求。
        exc (CustomAPIException): 抛出的自定义业务异常实例。
        
    Returns:
        JSONResponse: 带有明确业务错误码的统一响应包，HTTP 状态码固定为 200 以防前端网络层拦截。
    """
    content = {
        "code": exc.code,
        "success": False,
        "message": exc.message,
        "data": exc.data
    }
    return JSONResponse(status_code=status.HTTP_200_OK, content=jsonable_encoder(content))


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    """
    专门拦截 SQLAlchemy 抛出的底层数据库交互异常。
    
    当执行 CRUD 操作发生约束冲突（如重复记录）或连接中断时触发。
    在开发环境下会将具体 SQL 错误与堆栈透传至 data 字段，方便联调排错。
    
    Args:
        request (Request): 触发异常的原始 HTTP 请求。
        exc (SQLAlchemyError): SQLAlchemy 抛出的底层异常类。
    
    Returns:
        JSONResponse: 统一的 500 服务器错误响应（内部状态码 50001）。
    
    Raises:
        无: 此函数为顶层拦截器，只做异常吞噬与响应转化。
    """
    error_msg = str(exc)
    detail = "数据库开小差了，请稍后再试"
    
    # 比如未来收藏书籍时，如果重复收藏触发了唯一索引
    if isinstance(exc, IntegrityError):
        detail = "数据约束冲突（可能是重复操作）"

    error_data = None
    if settings.DEBUG:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": error_msg,
            "traceback": traceback.format_exc(), 
            "path": str(request.url)
        }
        
    content = {
        "code": 50001,
        "success": False,
        "message": detail,
        "data": error_data or {}
    }
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=content)

async def global_exception_handler(request: Request, exc: Exception):
    """
    系统的最后一道防线，拦截所有未被预见的致命崩溃。
    
    Args:
        request (Request): 发生崩溃的原始 HTTP 请求，用于日志记录。
        exc (Exception): 被捕获的原生 Python 或框架级异常。
        
    Returns:
        JSONResponse: 统一格式化的 HTTP 500 响应体，内部 code 固定为 50000。
    """
    print(f"[系统崩溃] {request.method} {request.url}")
    
    error_data = None
    if settings.DEBUG:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": str(exc),
            "traceback": traceback.format_exc(),
            "path": str(request.url)
        }

    content = {
        "code": 50000, 
        "success": False,
        "message": "服务器内部开小差了，工程师正在火速抢修", 
        "data": error_data or {}
    }
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=content)
