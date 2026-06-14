r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\exceptions.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:47:46
@Desc    : 全局异常处理与状态码字典模块。集中定义业务状态码枚举、自定义业务异常类，并提供 FastAPI 全局异常拦截器，确保所有报错均以标准 JSON 契约返回。
"""

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
import traceback
from enum import Enum
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from config.settings import settings

# 专门为 HTTP 标准错误（400, 401, 403, 404）准备的提示语常量
class HttpErrMsg:
    """HTTP 错误提示语字典常量。

    Attributes:
        LOGIN_FAILED (str): 400 Bad Request 的提示语。
        ACCOUNT_DISABLED (str): 403 Forbidden 的提示语。
        UNAUTHORIZED (str): 401 Unauthorized 的提示语。
        PERMISSION_DENIED (str): 403 Forbidden 的提示语。
        NOT_FOUND (str): 404 Not Found 的提示语。
    """
    LOGIN_FAILED = "用户名或密码错误"
    ACCOUNT_DISABLED = "账号已被禁用"
    UNAUTHORIZED = "凭证无效或已过期，请重新登录"
    PERMISSION_DENIED = "权限不足，拒绝访问"
    NOT_FOUND = "请求的资源或路由不存在"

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
        DEVICE_FORBIDDEN_ACCESS (int): 10006, 设备越权访问被禁止。
        DEVICE_NOT_FOUND (int): 10007, 设备不存在。
        DEVICE_BOOK_NOT_FOUND (int): 10008, 未查找到书籍。

        BUSINESS_PARAM_ERROR (int): 20001, 客户端传参格式错误。
        PAYLOAD_TOO_LARGE (int): 20002, 上传图像二进制流体积过大。
        METHOD_NOT_ALLOW (int): 20003, HTTP 请求方法不支持。
        ADMIN_NOT_FOUND (int): 20004, 目标管理员不存在。
        ADMIN_ALREADY_DELETED (int): 20005, 该管理员已被删除。
        ADMIN_CANT_DELETE (int): 20006, 系统禁止删除正常状态的账号。
        ADMIN_ALREADY_EXISTS (int): 20007, 该用户名已被占用。
        CANT_DELETE_SELF (int): 20008, 系统禁止删除当前登录的账号。
        ADMIN_PERMISSION_DENIED (int): 20009, 管理员权限不足，拒绝访问。
        PASSWORD_INCORRECT (int): 20010, 管理员密码错误。
        NEW_PASSWORD_SAME_AS_OLD (int): 20011, 新密码不能与旧密码相同。

        BOOK_NOT_EXISTS (int): 20110, 书籍不存在。
        BOOK_ALREADY_EXISTS (int): 20111, 书籍已存在。

        PENDING_BOOK_NOT_EXISTS (int): 20212, 待审核记录不存在。
        PENDING_BOOK_ALREADY_REVIEWED (int): 20213, 该记录已审核，不能重复操作。
        REJECTED_REASON_REQUIRED (int): 20214, 驳回操作必须提供理由。

        CATEGORY_ALREADY_EXISTS (int): 20301, 分类已存在。
        CATEGORY_HAS_BOOKS (int): 20302, 该分类下存在书籍或待审核记录，禁止删除。
        CATEGORY_NOT_FOUND (int): 20303, 分类不存在。

        SEARCH_LOG_NOT_FOUND (int): 20401, 搜索日志详情不存在。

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
    DEVICE_FORBIDDEN_ACCESS = 10006
    DEVICE_NOT_FOUND = 10007
    DEVICE_BOOK_NOT_FOUND = 10008

    BUSINESS_PARAM_ERROR = 20001
    PAYLOAD_TOO_LARGE = 20002
    METHOD_NOT_ALLOW = 20003
    ADMIN_NOT_EXISTS = 20004
    ADMIN_ALREADY_DELETED = 20005
    ADMIN_CANT_DELETE = 20006
    ADMIN_ALREADY_EXISTS = 20007
    CANT_DELETE_SELF = 20008
    ADMIN_PERMISSION_DENIED = 20009
    PASSWORD_INCORRECT = 20010
    NEW_PASSWORD_SAME_AS_OLD = 20011

    BOOK_NOT_EXISTS = 20101
    BOOK_ALREADY_EXISTS = 20102

    PENDING_BOOK_NOT_EXISTS = 20201
    PENDING_BOOK_ALREADY_REVIEWED = 20202
    REJECTED_REASON_REQUIRED = 20203

    CATEGORY_ALREADY_EXISTS = 20301
    CATEGORY_HAS_BOOKS = 20302
    CATEGORY_NOT_FOUND = 20303

    SEARCH_LOG_NOT_FOUND = 20401

    LLM_RECOMMEND_BUSY = 30001
    LLM_VALIDATION_FAILED = 30002
    CONCURRENCY_LIMIT = 30003
    ALGORITHM_TIMEOUT_1 = 30004
    ALGORITHM_TIMEOUT_2 = 30005
    SYS_RES_EXHAUSTED = 30006
    YOLO_SERVER_BUSY = 30007

ERROR_MESSAGES = {
    ErrorCode.FRONT_QUALITY_LOW: "请补光或保持镜头稳定",
    ErrorCode.YOLO_CONF_TOO_LOW: "请靠近书脊拍摄",
    ErrorCode.WEAK_FEATURE_WARN: "正在努力识别，请保持稳定",
    ErrorCode.OCR_TEXT_EMPTY: "未提取到有效文字",
    ErrorCode.BOOK_NOT_FOUND: "未找到目标书籍，请更换区域",
    ErrorCode.DEVICE_FORBIDDEN_ACCESS: "设备访问被禁止，拒绝越权",
    ErrorCode.DEVICE_NOT_FOUND: "设备不存在",
    ErrorCode.DEVICE_BOOK_NOT_FOUND: "未查找到书籍",

    ErrorCode.BUSINESS_PARAM_ERROR: "业务级参数格式错误",
    ErrorCode.PAYLOAD_TOO_LARGE: "上传图像体积过大",
    ErrorCode.METHOD_NOT_ALLOW: "请求方法不支持",

    ErrorCode.ADMIN_NOT_EXISTS: "管理员不存在",
    ErrorCode.ADMIN_ALREADY_DELETED: "该账号已注销",
    ErrorCode.ADMIN_CANT_DELETE: "该账号处于正常状态，无需撤销注销",
    ErrorCode.ADMIN_ALREADY_EXISTS: "管理员用户名已存在",
    ErrorCode.CANT_DELETE_SELF: "系统禁止删除当前登录的账号",
    ErrorCode.ADMIN_PERMISSION_DENIED: "管理员权限不足，拒绝访问",
    ErrorCode.PASSWORD_INCORRECT: "管理员密码错误",
    ErrorCode.NEW_PASSWORD_SAME_AS_OLD: "新密码不能与旧密码相同",
    ErrorCode.BOOK_NOT_EXISTS: "书籍不存在",
    ErrorCode.BOOK_ALREADY_EXISTS: "书籍已存在",

    ErrorCode.PENDING_BOOK_NOT_EXISTS: "待审核记录不存在",
    ErrorCode.PENDING_BOOK_ALREADY_REVIEWED: "该记录已审核，不能重复操作",
    ErrorCode.REJECTED_REASON_REQUIRED: "请填写驳回原因",

    ErrorCode.CATEGORY_ALREADY_EXISTS: "分类已存在",
    ErrorCode.CATEGORY_HAS_BOOKS: "该分类下存在书籍或待审核记录，禁止删除",
    ErrorCode.CATEGORY_NOT_FOUND: "分类不存在",

    ErrorCode.SEARCH_LOG_NOT_FOUND: "搜索日志详情不存在",

    ErrorCode.LLM_RECOMMEND_BUSY: "推荐服务暂不可用",
    ErrorCode.LLM_VALIDATION_FAILED: "大模型语义校验失效",
    ErrorCode.CONCURRENCY_LIMIT: "当前请求人数较多，请稍候",
    ErrorCode.ALGORITHM_TIMEOUT_1: "识别超时，正在发起重试",
    ErrorCode.ALGORITHM_TIMEOUT_2: "识别困难，尝试降级识别",
    ErrorCode.SYS_RES_EXHAUSTED: "服务器正忙，请稍后重试",
    ErrorCode.YOLO_SERVER_BUSY: "后端 yolo 引擎尚未初始化完成，请稍后重试"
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
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=jsonable_encoder(content))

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
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=jsonable_encoder(content))

async def http_exception_handler(request: Request, exc: HTTPException):
    """
    专门拦截 FastAPI 自带的 HTTPException，比如 401未授权、403禁止访问、404找不到路由等，将其格式化为我们统一的 ResponseModel 结构，同时保留原本的 HTTP 状态码。
    
    Args:
        request (Request): 触发异常的原始 HTTP 请求。
        exc (HTTPException): FastAPI 抛出的 HTTPException 实例，包含 status_code 和 detail。
    
    Returns:
        JSONResponse: 以 HTTPException 的 status_code 作为响应状态码，内容格式化为统一的 ResponseModel 结构。
    
    Raises:
        无
    """
    
    content = {
        "code": exc.status_code,  # 直接用 HTTP 状态码作为业务码（比如 404, 401）
        "success": False,
        "message": str(exc.detail), # 提取详细错误信息
        "data": {}
    }
    return JSONResponse(status_code=exc.status_code, content=jsonable_encoder(content))

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    专门拦截 FastAPI 底层数据校验失败（422 Unprocessable Entity）的异常，如：前端漏传必填参数、数据类型错误（如要求 int 传了 str）等。
    
    Args:
        request (Request): 触发异常的原始 HTTP 请求。
        exc (RequestValidationError): FastAPI 抛出的数据校验异常实例，包含错误详情列表。
    
    Returns:
        JSONResponse: 以 422 状态码响应，内容格式化为统一的 ResponseModel 结构，并在 message 字段提供友好的错误提示。
    
    Raises:
        无
    """
    
    # 获取完整的错误列表
    errors = exc.errors()
    error_details = []
    for error in errors:
        # 获取出错的字段路径，比如 ['header', 'authorization']
        field = ".".join([str(loc) for loc in error["loc"]])
        msg = error["msg"]
        error_details.append(f"参数 {field}: {msg}")
    
    # 将详细报错放入 data 中返回
    return JSONResponse(
        status_code=422, # 遵循 HTTP 状态码规范
        content={
            "code": 422,
            "success": False,
            "message": "请求参数格式校验失败",
            "data": {"details": error_details}
        }
    )

