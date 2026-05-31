r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\cv.py
@Author  : 刘欣然
@Date    : 2026-04-11 23:42:26
@Desc    : 计算机视觉相关的 Pydantic 模型定义模块，专门用于图像识别接口的数据结构契约。包括图书信息、AR坐标、调试信息等核心业务数据模型，确保后端处理逻辑与前端展示需求之间的无缝对接和文档一致性。
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class SearchLevelEnum(str, Enum):
    """
    搜索层级枚举，表示图像识别过程中不同算法的命中层级，用于区分识别结果的来源和置信度评估。
    
    attributes:
        PRIMARY: 原始书名，未经过搜索
        SQL: 通过 SQL 精确匹配获得的结果，通常具有最高的置信度，因为它基于结构化数据的直接查询。
        Levenshtein: 通过 Levenshtein 编辑距离算法获得的结果，适用于 OCR 识别文本与数据库记录之间的模糊匹配，置信度较高但可能存在误差。
        LLM: 通过大语言模型（LLM）推理获得的结果，
    """
    PRIMARY = "PRIMARY"
    SQL = "SQL"
    Levenshtein = "Levenshtein"
    LLM = "LLM"

class BookInfo(BaseModel):
    """
    图书信息模型，用于封装图像识别接口返回的书籍相关数据
    
    Attributes:
        title(str): 图书名称
        author(Optional[str]): 图书作者
        cover_url(Optional[str]): 封面图片URL
        recommendation(Optional[str]): 大模型生成的专属推荐或默认语
        
        # AR 坐标映射
        normalized_x(float): 归一化中心 X (0-1)
        normalized_y(float): 归一化中心 Y (0-1)
        normalized_w(float): 书脊框宽度比例 (0-1)
        normalized_h(float): 书脊框高度比例 (0-1)
        
        # 算法指标
        yolo_confidence: float = Field(..., description="YOLO 置信度", example=0.85)
        ocr_confidence: float = Field(..., description="OCR 置信度", example=0.90)
        search_level: SearchLevelEnum = Field(..., description="命中层级：SQL / Levenshtein / LLM", example="Levenshtein")
    """
    
    title: str = Field(..., description="图书名称", example="深度学习")
    author: Optional[str] = Field(None, description="图书作者", example="Ian Goodfellow")
    cover_url: Optional[str] = Field(None, description="封面图片URL")
    recommendation: Optional[str] = Field(None, description="大模型生成的专属推荐或默认语")
    
    # AR 坐标映射
    normalized_x: float = Field(..., description="归一化中心 X", example=0.24)
    normalized_y: float = Field(..., description="归一化中心 Y", example=0.28)
    normalized_w: float = Field(..., description="书脊框宽度比例", example=0.68)
    normalized_h: float = Field(..., description="书脊框高度比例", example=0.36)
    
    # 算法指标
    yolo_confidence: float = Field(..., description="YOLO 置信度", example=0.85)
    ocr_confidence: float = Field(..., description="OCR 置信度", example=0.90)
    search_level: SearchLevelEnum = Field(..., description="命中层级：SQL / Levenshtein / LLM", example="Levenshtein")

class RecognizeResponseData(BaseModel):
    """
    视觉目标识别与定位接口的响应数据模型

    Attributes:
        process_time_ms(int): 后端总处理耗时，单位毫秒
        result(List[BookInfo]): 画面中所有识别出的图书列表，包含书籍信息和坐标映射数据
        total_books(int): 识别出的图书总数，便于前端展示和统计分析
    """
    result: List[BookInfo] = Field(..., description="画面中所有识别出的图书列表")
    total_books: int = Field(..., description="识别出的图书总数", example=3)
    process_time_ms: int = Field(..., description="后端总处理耗时", example=320)
