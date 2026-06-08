r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\sse.py
@Author  : 刘欣然
@Date    : 2026-06-07 17:47:44
@Desc    : 定义 CV 模块 SSE 流式响应的数据契约，规范后端推送给前端的事件结构与状态枚举，确保前后端交互的类型安全与语义一致。
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum
from schemas.cv import BookInfo

class SSEStatusEnum(str, Enum):
    """
    SSE 流式响应状态机枚举。
    用于规范后端推送给前端的生命周期状态，杜绝魔法字符串，实现前后端状态同步。
    
    Attributes:
        YOLO_DONE: YOLO 定位及视锥中心截断完成，告知前端准备识别的总数。
        PROCESSING: 单本书籍识别完成，推送带有完整坐标和文本信息的 JSON 结构。
        END: 本次推流正常结束，包含后端总耗时统计。
        ERROR: 后端处理过程中发生致命异常，流中断。
    """
    YOLO_DONE = "yolo_done"
    PROCESSING = "processing"
    END = "end"
    ERROR = "error"

class SSEBaseEvent(BaseModel):
    """所有 SSE 响应事件的基类，强制约束必须包含 status 字段"""
    status: SSEStatusEnum = Field(..., description="事件生命周期状态字")

class SSEYoloDoneEvent(SSEBaseEvent):
    status: SSEStatusEnum = SSEStatusEnum.YOLO_DONE
    total: int = Field(..., description="检测到的图书总数", example=12)
    msg: str = Field(..., description="业务提示语")

class SSEProcessingEvent(SSEBaseEvent):
    status: SSEStatusEnum = SSEStatusEnum.PROCESSING
    index: int = Field(..., description="当前处理的图书索引（从1开始）", example=1)
    data: BookInfo = Field(..., description="图书的核心AR数据与匹配文本")

class SSEEndEvent(SSEBaseEvent):
    status: SSEStatusEnum = SSEStatusEnum.END
    process_time_ms: Optional[int] = Field(None, description="后端总处理耗时", example=1450)
    total_processed: Optional[int] = Field(None, description="实际成功处理的总图书数", example=12)
    msg: Optional[str] = Field(None, description="特殊结束情况下的提示语")

class SSEErrorEvent(SSEBaseEvent):
    status: SSEStatusEnum = SSEStatusEnum.ERROR
    msg: str = Field(..., description="异常报错的详细描述信息")