r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\schema_search_engine.py
@Author  : 刘欣然
@Date    : 2026-06-12 02:28:22
@Desc    : 三级检索引擎的统一返回数据结构定义
"""

from pydantic import BaseModel, Field
from typing import Optional

class SearchEngineResult(BaseModel):
    """三级检索引擎的统一返回结构"""
    title: str = Field(..., description="书籍名称")
    author: str = Field(default="未知", description="书籍作者")
    isbn: str = Field(default="", description="ISBN")
    cover_url: str = Field(default="", description="封面图")
    recommendation: str = Field(default="", description="推荐语(通常由大模型提供)")
    confidence: float = Field(..., description="当前层级的匹配置信度")
    search_level: str = Field(..., description="命中层级: 1-SQL, 2-模糊, 3-LLM, 0-未找到")
    is_pending: bool = Field(default=False, description="是否属于待审核的幻觉/新生数据")
    cached_ocr_conf: float = Field(default=0.0, description="写入缓存时的OCR置信度")