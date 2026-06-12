r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\schema_llm.py
@Author  : 刘欣然
@Date    : 2026-06-11 15:53:55
@Desc    : 大模型模块的数据验证与序列化契约
"""

from pydantic import BaseModel, Field

class RecommendResponseData(BaseModel):
    """
    大模型推荐语响应数据结构
    """
    book_title: str = Field(..., description="书籍名称")
    recommendation: str = Field(..., description="大模型生成的推荐语")