r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\cv_websocket.py
@Author  : 刘欣然
@Date    : 2026-06-07 18:03:20
@Desc    : WebSocket 双向通信 Pydantic 事件模型，用于规范长连接状态机契约。
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from schemas.cv import BookInfo  # 复用核心的图书实体模型

class WSStatusEnum(str, Enum):
    """WebSocket 响应状态机枚举"""
    SUCCESS = "success"
    EMPTY = "empty"
    ERROR = "error"

class WSBaseEvent(BaseModel):
    """所有 WebSocket 响应事件的基类"""
    status: WSStatusEnum = Field(..., description="当前帧的处理状态")

class WSSuccessEvent(WSBaseEvent):
    """成功识别到目标的事件帧"""
    status: WSStatusEnum = WSStatusEnum.SUCCESS
    process_time_ms: int = Field(..., description="该帧从解码到 OCR 的总耗时(ms)")
    total: int = Field(..., description="该帧识别出的图书总数")
    data: List[BookInfo] = Field(..., description="画面中所有图书的集合")

class WSEmptyEvent(WSBaseEvent):
    """未检测到任何目标的事件帧"""
    status: WSStatusEnum = WSStatusEnum.EMPTY
    data: list = Field(default_factory=list, description="前端清空画布的标识")

class WSErrorEvent(WSBaseEvent):
    """发生异常的事件帧"""
    status: WSStatusEnum = WSStatusEnum.ERROR
    code: int = Field(500, description="错误码")
    msg: str = Field(..., description="错误原因描述")