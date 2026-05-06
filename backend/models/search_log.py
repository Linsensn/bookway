r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\search_log.py
@Author  : 封旭清
@Date    : 2026-03-28 15:32:45
@Desc    : 搜索日志模型，记录用户每次书籍检索的行为与结果，用于数据分析与异常溯源。
"""

from sqlalchemy import Column, Integer, String, Text, Float, Boolean, Enum
from models.base import BaseModel
import enum


class SearchResultType(str, enum.Enum):
    """
    检索结果类型枚举
    
    Attributes:
        EXACT: 精确匹配（如书名直接命中）
        FUZZY: 模糊匹配（如书名模糊匹配）
        LLM: 大模型语义匹配（如通过大模型理解用户意图后匹配）
        NOT_FOUND: 未找到任何匹配
    """
    EXACT = "exact"           # 精确匹配
    FUZZY = "fuzzy"           # 模糊匹配
    LLM = "llm"               # 大模型语义匹配
    NOT_FOUND = "not_found"  # 未找到


class SearchLog(BaseModel):
    """
    搜索日志表。

    记录每次书籍检索的完整链路，用于数据分析、算法优化与异常溯源。

    Attributes:
        device_id (str): 设备唯一标识，用于并发限流与日志追踪
        search_keyword (str): 用户搜索的书名或ISBN
        image_hash (str): 图像特征指纹（SHA256），用于Redis去重
        result_type (enum): 检索结果类型
        matched_book_id (int): 匹配到的书籍ID（可为NULL）
        confidence (float): 匹配置信度（0.0-1.0）
        yolo_confidence (float): YOLO检测置信度
        ocr_text (str): OCR提取的原始文本
        retry_count (int): 重试次数
        is_success (bool): 是否成功命中
        error_code (str): 失败时的错误码
        error_message (str): 失败时的错误信息
        process_time_ms (int): 处理耗时（毫秒）
    """

    __tablename__ = "search_logs"

    device_id = Column(String(64), nullable=False, index=True, comment="设备ID")
    search_keyword = Column(String(255), nullable=True, comment="搜索关键词")
    image_hash = Column(String(64), nullable=True, index=True, comment="图像指纹")
    result_type = Column(Enum(SearchResultType), nullable=True, comment="结果类型")
    matched_book_id = Column(Integer, nullable=True, comment="匹配书籍ID")
    confidence = Column(Float, nullable=True, comment="匹配置信度")
    yolo_confidence = Column(Float, nullable=True, comment="YOLO置信度")
    ocr_text = Column(Text, nullable=True, comment="OCR原始文本")
    retry_count = Column(Integer, default=0, comment="重试次数")
    is_success = Column(Boolean, default=False, comment="是否成功")
    error_code = Column(String(20), nullable=True, comment="错误码")
    error_message = Column(Text, nullable=True, comment="错误信息")
    process_time_ms = Column(Integer, nullable=True, comment="处理耗时(ms)")
