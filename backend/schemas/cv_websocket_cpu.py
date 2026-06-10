r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\cv_websocket.py
@Author  : 刘欣然
@Date    : 2026-06-07 18:03:20
@Desc    : WebSocket 双向通信 Pydantic 事件模型，用于规范长连接状态机契约。
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from schemas.cv import SearchLevelEnum

class WSStatusEnum(str, Enum):
    """
    WebSocket 双向流状态机枚举。
    """
    YOLO_DONE = "yolo_done"
    PROCESSING = "processing"
    END = "end"
    ERROR = "error"
    EMPTY = "empty" # 扩展一个状态：画面中没书时触发

class WSBaseEvent(BaseModel):
    """所有 WS 响应事件的基类"""
    event: WSStatusEnum = Field(..., description="事件生命周期状态字")

class WSYoloBox(BaseModel):
    book_id: str = Field(..., description="该图书在当前帧的唯一追踪ID")
    yolo_confidence: float = Field(..., description="YOLO 检测置信度")
    normalized_x: float = Field(...)
    normalized_y: float = Field(...)
    normalized_w: float = Field(...)
    normalized_h: float = Field(...)

class WSYoloDoneEvent(WSBaseEvent):
    event: WSStatusEnum = WSStatusEnum.YOLO_DONE
    total: int = Field(..., description="检测到的图书总数")
    msg: str = Field(..., description="业务提示语")
    data: List[WSYoloBox] = Field(default_factory=list, description="YOLO边框数据")

class WSProcessingData(BaseModel):
    title: str
    author: str
    cover_url: str
    recommendation: str
    ocr_confidence: float
    search_level: int = SearchLevelEnum.PRIMARY.value

class WSProcessingEvent(WSBaseEvent):
    event: WSStatusEnum = WSStatusEnum.PROCESSING
    index: int = Field(..., description="当前处理的图书索引（从1开始）")
    book_id: str = Field(..., description="对应 YOLO 阶段下发的唯一追踪ID")
    data: WSProcessingData = Field(..., description="OCR 解析结果数据")

class WSEndEvent(WSBaseEvent):
    event: WSStatusEnum = WSStatusEnum.END
    process_time_ms: Optional[int] = Field(None, description="后端总处理耗时")
    total_processed: Optional[int] = Field(None, description="实际成功处理的总图书数")
    msg: Optional[str] = Field(None, description="提示语")

class WSErrorEvent(WSBaseEvent):
    event: WSStatusEnum = WSStatusEnum.ERROR
    code: int = Field(500, description="错误码")
    msg: str = Field(..., description="异常报错的详细描述信息")

class WSEmptyEvent(WSBaseEvent):
    event: WSStatusEnum = WSStatusEnum.EMPTY
    msg: str = Field("未检测到任何有效书脊", description="提示语")