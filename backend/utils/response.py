r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (Bookway)
@File    : backend\utils\response.py
@Author  : 刘欣然
@Date    : 2026-03-21 21:37:36
@Desc    : 全局响应工具模块，定义一个 success 函数用于快速生成符合 ResponseModel 规范的成功响应字典，简化各路由处理函数中的重复代码，提高开发效率与代码可读性。
"""


from typing import Any
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from utils.exceptions import ErrorCode

def success(data: Any = None, message: str = "请求成功", code: int = 200) -> JSONResponse:
    """
    快捷生成成功响应字典的工具函数。
    
    Args:
        data (Any, optional): 需要返回给前端的业务数据，默认为 None。
        message (str, optional): 成功提示信息，经过脱敏处理后可直接用于前端弹窗或 UI 引导，默认为 "请求成功"。
        code (int, optional): 业务状态码，默认为 200，表示绝对成功。1xxxx-3xxxx 的状态码请使用 fail() 函数并传入对应的 ErrorCode 枚举。
        
    Returns:
        JSONResponse: 包含成功信息的 JSON 响应对象，符合 ResponseModel 规范。
    """
    content = {
        "code": code,
        "success": True,
        "message": message,
        "data": data if data is not None else {}
    }
    return JSONResponse(content=jsonable_encoder(content))

def fail(code: ErrorCode, message: str, data: Any = None, status_code: int = 200) -> JSONResponse:
    """
    快捷返回失败响应（用于不抛出异常，直接 return 的场景）。
    强制要求传入 ErrorCode 枚举，防止组员乱写错误码。
    
    Args:
        code (ErrorCode): 业务错误码枚举，强制规范错误码使用。
        message (str): 错误提示信息，经过脱敏处理后可直接用于前端弹窗或 UI 引导。
        data (Any, optional): 需要返回给前端的错误相关数据，默认为 None。
        status_code (int, optional): HTTP 状态码，默认为 200，表示业务层面失败但 HTTP 请求成功。
    
    Returns:
        JSONResponse: 包含错误信息的 JSON 响应对象。

    """
    content = {
        "code": code.value,
        "success": False,
        "message": message,
        "data": data if data is not None else {}
    }
    return JSONResponse(status_code=status_code, content=jsonable_encoder(content))