r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\cv.py
@Author  : 刘欣然
@Date    : 2026-04-11 23:42:26
@Desc    : 计算机视觉相关的 Pydantic 模型定义模块，专门用于图像识别接口的数据结构契约。包括图书信息、AR坐标、调试信息等核心业务数据模型，确保后端处理逻辑与前端展示需求之间的无缝对接和文档一致性。
"""
from pydantic import BaseModel, Field
from typing import Optional

class BookInfo(BaseModel):
    """
    图书信息模型，用于封装图像识别接口返回的核心图书数据
    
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
    """
    AR坐标模型，用于封装图像识别接口返回的增强现实定位数据
    
    Attributes:
        normalized_x(float): 归一化二维X坐标 (0-1)
        normalized_y(float): 归一化二维Y坐标 (0-1)
        distance_est(float): 预估物理距离(米)
        confidence(float): 综合置信度 (YOLO + OCR)
    """
    normalized_x: float = Field(..., description="归一化二维X坐标 (0-1)")
    normalized_y: float = Field(..., description="归一化二维Y坐标 (0-1)")
    distance_est: float = Field(..., description="预估物理距离(米)")
    confidence: float = Field(..., description="综合置信度 (YOLO + OCR)")

class DebugInfo(BaseModel):
    """
    调试信息模型，用于封装图像识别接口返回的后端处理细节数据，辅助前端开发和测试人员进行问题定位和性能优化。

    Attributes:
        search_level(str): 命中层级：SQL / Levenshtein / LLM
        process_time_ms(int): 后端总处理耗时（毫秒）
    """
    search_level: str = Field(..., description="命中层级：SQL / Levenshtein / LLM")
    process_time_ms: int = Field(..., description="后端总处理耗时（毫秒）")

class RecognizeResponseData(BaseModel):
    """
    图像识别接口响应数据模型，封装了图书信息、AR坐标和调试信息等核心业务数据结构，确保前后端数据契约的一致性和文档的准确性。

    Attributes:
        search_level(str): 命中层级：SQL / Levenshtein / LLM
        process_time_ms(int): 后端总处理耗时（毫秒）
    """
    book_info: BookInfo
    ar_coordinate: ARCoordinate
    debug_info: DebugInfo