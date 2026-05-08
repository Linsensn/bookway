r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\search_log.py
@Author  : 刘欣然
@Date    : 2026-05-05 19:37:12
@Desc    : 搜索日志的数据验证与序列化契约
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class SearchLogResponse(BaseModel):
    """
    搜索日志记录的响应序列化结构
    
    attributes:
        id: 日志ID
        device_id: 设备ID
        search_keyword: 搜索关键词
        image_hash: 图像指纹
        result_type: 结果类型
        matched_book_id: 匹配书籍ID
        confidence: 匹配置信度
        yolo_confidence: YOLO置信度
        ocr_text: OCR原始文本
        retry_count: 重试次数
        is_success: 是否成功
        error_code: 错误码
        error_message: 错误信息
        process_time_ms: 处理耗时(ms)
        created_at: 记录时间
    """
    id: int = Field(..., description="日志ID")
    device_id: str = Field(..., max_length=64, description="设备ID")
    search_keyword: Optional[str] = Field(default=None, max_length=255, description="搜索关键词")
    image_hash: Optional[str] = Field(default=None, max_length=64, description="图像指纹")
    result_type: Optional[str] = Field(default=None, description="结果类型")
    matched_book_id: Optional[int] = Field(default=None, description="匹配书籍ID")
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="匹配置信度")
    yolo_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="YOLO置信度")
    ocr_text: Optional[str] = Field(default=None, description="OCR原始文本")
    retry_count: Optional[int] = Field(default=0, description="重试次数")
    is_success: bool = Field(default=False, description="是否成功")
    error_code: Optional[str] = Field(default=None, max_length=20, description="错误码")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    process_time_ms: Optional[int] = Field(default=None, description="处理耗时(ms)")
    created_at: datetime = Field(..., description="记录时间")
    class Config:
        from_attributes = True
        use_enum_values = True

class KeywordStat(BaseModel):
    """
    搜索关键词统计数据结构

    attributes:
        keyword: 搜索词
        count: 搜索次数
    """
    keyword: str = Field(..., description="搜索词")
    count: int = Field(..., description="搜索次数")

class SearchLogStatsResponse(BaseModel):
    """
    搜索日志统计响应结构

    attributes:
        avg_process_time_ms: 平均处理耗时(ms)
        llm_hit_rate: 大模型命中率(%)
        success_rate: 整体搜索成功率(%)
        top_keywords: 热门搜索词 Top 10
    """
    avg_process_time_ms: float = Field(..., description="平均处理耗时(ms)")
    llm_hit_rate: float = Field(..., description="大模型命中率(%)")
    success_rate: float = Field(..., description="整体搜索成功率(%)")
    top_keywords: List[KeywordStat] = Field(..., description="热门搜索词 Top 10")