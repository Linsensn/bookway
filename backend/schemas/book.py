r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\book.py
@Author  : 刘欣然
@Date    : 2026-04-21 01:16:48
@Desc    : 馆藏书籍模块的数据验证与序列化契约
"""

from typing import Optional, List
from datetime import date
from pydantic import BaseModel, Field, ConfigDict

class BookCreateRequest(BaseModel):
    """
    创建书籍的请求体验证
    
    attributes:
        title: 书籍标题，必填，长度限制 1-255 字符
        author: 书籍作者，必填，长度限制 1-255 字符
        isbn: 书籍ISBN，必填，长度限制 1-20 字符
        publisher: 书籍出版社，选填
        publish_date: 书籍出版日期，选填
        location: 书籍馆藏位置，必填，长度限制 1-100 字符
        cover_url: 书籍封面图片URL，选填
        summary: 书籍简介，选填
        category_tag: 书籍分类标签，选填
    """
    title: str = Field(..., min_length=1, max_length=255, description="书籍标题")
    author: str = Field(..., min_length=1, max_length=255, description="书籍作者")
    isbn: str = Field(..., min_length=1, max_length=20, description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    location: str = Field(..., min_length=1, max_length=100, description="书籍馆藏位置")
    cover_url: Optional[str] = Field(default=None, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, description="书籍简介")
    category_tag: Optional[str] = Field(default=None, description="书籍分类标签")

class BookUpdateRequest(BaseModel):
    """
    更新书籍的请求体验证

    attributes:
        title: 书籍标题，选填，长度限制 1-255 字符
        author: 书籍作者，选填，长度限制 1-255 字符
        isbn: 书籍ISBN，选填，长度限制 1-20 字符
        publisher: 书籍出版社，选填
        publish_date: 书籍出版日期，选填
        location: 书籍馆藏位置，选填，长度限制 1-100 字符
        cover_url: 书籍封面图片URL，选填
        summary: 书籍简介，选填
        category_tag: 书籍分类标签，选填
    """
    title: Optional[str] = Field(default=None, min_length=1, max_length=255, description="书籍标题")
    author: Optional[str] = Field(default=None, min_length=1, max_length=255, description="书籍作者")
    isbn: Optional[str] = Field(default=None, min_length=1, max_length=20, description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    location: Optional[str] = Field(default=None, min_length=1, max_length=100, description="书籍馆藏位置")
    cover_url: Optional[str] = Field(default=None, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, description="书籍简介")
    category_tag: Optional[str] = Field(default=None, description="书籍分类标签")


class BookResponse(BaseModel):
    """
    书籍信息的响应序列化结构

    attributes:
        id: 书籍ID
        title: 书籍标题
        author: 书籍作者
        isbn: 书籍ISBN
        publisher: 书籍出版社
        publish_date: 书籍出版日期
        location: 书籍馆藏位置
        cover_url: 书籍封面图片URL
        summary: 书籍简介
        category_tag: 书籍分类标签
        created_at: 书籍记录创建时间
        updated_at: 书籍记录更新时间
    """
    id: int = Field(..., description="书籍ID")
    title: str = Field(..., description="书籍标题")
    author: str = Field(..., description="书籍作者")
    isbn: str = Field(..., description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    location: str = Field(..., description="书籍馆藏位置")
    cover_url: Optional[str] = Field(default=None, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, description="书籍简介")
    category_tag: Optional[str] = Field(default=None, description="书籍分类标签")
    created_at: date = Field(..., description="书籍记录创建时间")
    updated_at: date = Field(..., description="书籍记录更新时间")

    model_config = ConfigDict(from_attributes=True)

class CategoryListResponse(BaseModel):
    """
    书籍分类列表的响应序列化结构

    attributes:
        categories: 去重后的书籍分类标签列表
    """
    categories: List[str] = Field(..., description="去重后的书籍分类标签列表")