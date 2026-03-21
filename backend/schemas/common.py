r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (Bookway)
@File    : backend\schemas\common.py
@Author  : 刘欣然
@Date    : 2026-03-21 21:36:20
@Desc    : 全局通用的 Pydantic 模型定义模块，集中管理整个 FastAPI 应用中所有接口通用的数据结构契约，如统一响应模型、分页参数模型等，确保 API 文档的一致性与准确性。
"""

from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel, Field

# 定义一个泛型变量 T
T = TypeVar("T")

class ResponseModel(BaseModel, Generic[T]):
    """
    全局通用的 API 响应数据结构契约 (泛型类)。
    
    作为前后端交互的顶层标准数据外壳，强制规范了所有业务接口的返回格式。
    通过泛型 T 动态约束内层 data 的具体结构，以便 Swagger UI 能够正确推导并生成嵌套的接口文档。
    
    Attributes:
        code (int): 业务状态码。200 代表绝对成功，1xxxx 代表视觉与业务逻辑异常，2xxxx 代表通信参数异常，3xxxx 代表算力与资源限制异常。
        success (bool): 快速判断位。提供给前端 Axios 拦截器用于第一时间的成功/失败分发。
        message (str): 业务提示信息。经过脱敏处理，前端可直接将其用于 Toast 弹窗或 UI 引导。
        data (Any | T): 核心业务数据载体。成功时装载具体的字典或列表，触发异常时默认为空字典 {}。
    """
    
    code: int = Field(default=200, description="状态码：200代表成功，1xxxx-3xxxx代表具体业务异常")
    success: bool = Field(default=True, description="快速判断位：true为成功，false为失败")
    message: str = Field(default="请求成功", description="提示信息：可直接用于前端弹窗或 UI 引导")
    data: Any = Field(default_factory=dict, description="业务数据载体：异常时通常为 null 或 {}")