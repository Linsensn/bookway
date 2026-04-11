r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\cv.py
@Author  : 刘欣然
@Date    : 2026-04-11 23:42:26
@Desc    : 在此处输入模块功能描述
"""
from pydantic import BaseModel, Field
from typing import Optional

class BookInfo(BaseModel):
    """
    简述函数核心业务逻辑
    
    Attributes:
        title(str): 图书标题
        author(str): 作者
        cover_url(str): 封面图片URL
        recommendation(Optional[str]): 大模型生成的专属推荐或默认语
    """
    
    title: str = Field(..., description="图书标题")
    author: str = Field(..., description="作者")
    cover_url: str = Field(..., description="封面图片URL")
    recommendation: Optional[str] = Field(None, description="大模型生成的专属推荐或默认语")

class ARCoordinate(BaseModel):
    normalized_x: float = Field(..., description="归一化二维X坐标 (0-1)")
    normalized_y: float = Field(..., description="归一化二维Y坐标 (0-1)")
    distance_est: float = Field(..., description="预估物理距离(米)")
    confidence: float = Field(..., description="综合置信度 (YOLO + OCR)")

class DebugInfo(BaseModel):
    search_level: str = Field(..., description="命中层级：SQL / Levenshtein / LLM")
    process_time_ms: int = Field(..., description="后端总处理耗时")

class RecognizeResponseData(BaseModel):
    book_info: BookInfo
    ar_coordinate: ARCoordinate
    debug_info: DebugInfo