r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\search_log.py
@Author  : 刘欣然
@Date    : 2026-05-05 19:37:12
@Desc    : 搜索日志的数据验证与序列化契约
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime

class SearchLogCreateRequest(BaseModel):
    """
    创建搜索日志的请求体验证
    """
    device_id: str = Field(..., max_length=64, description="设备ID (必须与 Header 保持一致)")
    search_keyword: Optional[str] = Field(default=None, max_length=255, description="搜索关键词(目标书名)")
    
    snapshot: Optional[str] = Field(default=None, description="带有识别框的当前摄像头画面截图的 Base64 数据")
    os_type: Optional[str] = Field(default=None, max_length=50, description="操作系统")
    browser_type: Optional[str] = Field(default=None, max_length=50, description="浏览器环境")
    
    is_success: bool = Field(default=False, description="是否成功完成本次任务")
    target_found: bool = Field(default=False, description="是否命中了用户设定的目标搜寻书籍")
    total_books: int = Field(default=0, description="检测到的图书总数")
    
    error_code: Optional[str] = Field(default=None, max_length=20, description="错误码")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    process_time_ms: Optional[int] = Field(default=None, description="处理耗时(ms)")
    
    recognized_books: Optional[List[Dict[str, Any]]] = Field(default=None, description="当前画面中识别出的所有书籍数组")

class SearchLogResponse(BaseModel):
    """
    搜索日志记录的响应序列化结构
    
    attributes:
        id: 日志ID
        device_id: 设备ID
        search_keyword: 搜索关键词(目标书名)
        snapshot: 带有识别框的当前摄像头画面截图的 Base64 数据
        os_type: 操作系统(如 Android 12)
        browser_type: 浏览器环境(如 Chrome)
        is_success: 是否成功完成本次任务
        target_found: 是否命中了用户设定的目标搜寻书籍
        total_books: 检测到的图书总数
        error_code: 错误码
        error_message: 错误信息
        process_time_ms: 处理耗时(ms)
        recognized_books: 当前画面中识别出的所有书籍数组
        created_at: 记录时间
    """
    id: int = Field(..., description="日志ID")
    device_id: str = Field(..., max_length=64, description="设备ID")
    search_keyword: Optional[str] = Field(default=None, max_length=255, description="搜索关键词(目标书名)")
    
    snapshot: Optional[str] = Field(default=None, description="带有识别框的当前摄像头画面截图的 Base64 数据")
    os_type: Optional[str] = Field(default=None, max_length=50, description="操作系统")
    browser_type: Optional[str] = Field(default=None, max_length=50, description="浏览器环境")
    
    is_success: bool = Field(default=False, description="是否成功完成本次任务")
    target_found: bool = Field(default=False, description="是否命中了用户设定的目标搜寻书籍")
    total_books: int = Field(default=0, description="检测到的图书总数")
    
    error_code: Optional[str] = Field(default=None, max_length=20, description="错误码")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    process_time_ms: Optional[int] = Field(default=None, description="处理耗时(ms)")
    
    recognized_books: Optional[List[Dict[str, Any]]] = Field(default=None, description="当前画面中识别出的所有书籍数组")
    created_at: datetime = Field(..., description="记录时间")
    
    class Config:
        from_attributes = True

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
    success_rate: float = Field(..., description="整体搜索成功率(%)")
    top_keywords: List[KeywordStat] = Field(..., description="热门搜索词 Top 10")