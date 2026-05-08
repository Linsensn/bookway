r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\category.py
@Author  : 刘欣然
@Date    : 2026-05-04 22:08:11
@Desc    : 书籍分类模块的数据验证与序列化契约
"""

from pydantic import BaseModel, Field
from typing import List
from datetime import datetime

class CategoryBase(BaseModel):
    """
    创建分类基本请求验证

    attributes:
        name: 分类名称，必填，长度限制 1-50 字符
    """

    name: str = Field(..., min_length=1, max_length=50, description="分类名称，必须唯一")

class CategoryCreate(CategoryBase):
    """
    创建分类的请求验证

    attributes:
        name: 分类名称，必填，长度限制 1-50 字符
    """
    pass

class CategoryUpdate(CategoryBase):
    """
    更新分类的请求验证

    attributes:
        name: 分类名称，必填，长度限制 1-50 字符
    """
    pass

class CategoryBatchCreateRequest(BaseModel):
    """
    批量创建分类的请求验证

    attributes:
        names: 待新增的分类名称列表，不能为空
    """

    names: List[str] = Field(..., min_length=1, description="待新增的分类名称列表")

class CategoryBatchDeleteRequest(BaseModel):
    """
    批量删除分类的请求验证

    attributes:
        ids: 待删除的分类ID列表，不能为空
    """

    ids: List[int] = Field(..., min_length=1, description="待删除的分类ID列表")

class CategoryResponse(CategoryBase):
    """
    分类响应数据序列化契约

    attributes:
        id: 分类ID
        created_at: 创建时间
        updated_at: 更新时间
        name: 分类名称
    """

    id: int = Field(..., description="分类ID")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    class Config:
        from_attributes = True