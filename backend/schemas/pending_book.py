r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\pending_book.py
@Author  : 刘欣然
@Date    : 2026-04-21 02:20:21
@Desc    : 待审核书籍模块的数据验证与序列化契约
"""
from typing import Optional, List
from datetime import date, datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator

class PendingBookUpdateRequest(BaseModel):
    """
    更新待审核书籍的请求体验证
    
    attributes:
        title: 书籍标题，选填，长度限制 1-255 字符
        author: 书籍作者，选填，长度限制 1-255 字符
        isbn: 书籍ISBN，选填，长度限制 10-13 字符
        publisher: 书籍出版社，选填，长度限制 1-255 字符
        publish_date: 书籍出版日期，选填
        location: 书籍馆藏位置，选填，长度限制 1-100 字符
        cover_url: 书籍封面图片URL，选填，长度限制 1-500 字符
        summary: 书籍简介，选填，长度限制 1-1000 字符
        category_id: 书籍分类ID，选填，长度限制 1-50 字符
    """
    title: Optional[str] = Field(default=None, description="书籍标题")
    author: Optional[str] = Field(default=None, description="书籍作者")
    isbn: Optional[str] = Field(default=None, description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    cover_url: Optional[str] = Field(default=None, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, description="书籍简介")
    category_id: Optional[str] = Field(default=None, description="书籍分类ID")

class PendingBookReviewRequest(BaseModel):
    """
    审核待处理书籍的请求体验证

    attributes:
        action: 审核动作，必填，approve通过，reject驳回
        rejected_reason: 驳回原因，选填，驳回时必填，长度限制 1-500 字符
    """
    action: str = Field(..., pattern="^(approve|reject)$", description="审核动作：approve通过，reject驳回")
    rejected_reason: Optional[str] = Field(default=None, description="驳回原因（仅驳回时必填）")

class PendingBookResponse(BaseModel):
    """
    待审核书籍的响应序列化结构

    attributes:
        id: 待审核记录ID
        title: 书籍标题
        author: 书籍作者
        isbn: 书籍ISBN
        publisher: 书籍出版社
        publish_date: 书籍出版日期 
        location: 书籍馆藏位置
        cover_url: 书籍封面图片URL
        summary: 书籍简介
        category: 书籍分类标签
        status: 当前审核状态
        rejected_reason: 驳回原因
        search_keyword: 用户当时检索的关键词
        device_id: 提交人的设备或用户ID
        created_at: 提交时间
    """
    id: int = Field(..., description="待审核记录ID")
    title: Optional[str] = Field(default=None, description="书籍标题")
    author: Optional[str] = Field(default=None, description="书籍作者")
    isbn: Optional[str] = Field(default=None, description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    cover_url: Optional[str] = Field(default=None, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, description="书籍简介")
    category: Optional[str] = Field(default=None, description="书籍分类标签")

    status: str = Field(..., description="当前审核状态")
    rejected_reason: Optional[str] = Field(default=None, description="驳回原因")
    search_keyword: Optional[str] = Field(default=None, description="用户当时检索的关键词")
    device_id: Optional[str] = Field(default=None, description="提交人的设备或用户ID")
    created_at: datetime = Field(..., description="提交时间")

    # use_enum_values=True 能够自动将 SQLAlchemy 的 Enum 提取为字符串
    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    @field_validator("category", mode="before")
    @classmethod
    def transform_category_to_string(cls, v):
        # 如果 v 是 SQLAlchemy 的 Category 关系对象，提取其 name 属性
        if hasattr(v, "name"):
            return v.name
        # 如果已经是字符串（如直接从字段读取），直接返回
        return v

class PendingStatsResponse(BaseModel):
    """
    待审核书籍的统计数据响应

    attributes:
        pending: 待审核的数量
        approved: 已通过的数量
        rejected: 已驳回的数量
        total: 总提交数量
    """

    pending: int = Field(..., description="待审核的数量")
    approved: int = Field(..., description="已通过的数量")
    rejected: int = Field(..., description="已驳回的数量")
    total: int = Field(..., description="总提交数量")

class ReviewResponse(BaseModel):
    """
    审核操作的返回结果

    attributes:
        id: 待审核记录ID
        approved_book_id: 若通过，生成的正式书籍ID
        title: 书籍标题
    """
    id: int = Field(..., description="待审核记录ID")
    approved_book_id: Optional[int] = Field(default=None, description="若通过，生成的正式书籍ID")
    title: Optional[str] = Field(default=None, description="书籍标题")

class PendingBookCreateRequest(BaseModel):
    """
    创建待审核书籍的请求体验证

    attributes:
        title: 书籍标题，必填，长度限制 1-255 字符
        author: 书籍作者，可选
        isbn: 书籍ISBN，可选
        publisher: 书籍出版社，可选
        publish_date: 书籍出版日期，可选
        cover_url: 书籍封面图片URL，可选
        summary: 书籍简介，可选
        category_id: 书籍分类ID，可选
        search_keyword: 触发搜索关键词，可选
        device_id: 设备ID，可选
    """
    title: str = Field(..., min_length=1, max_length=255, description="书籍标题")
    author: Optional[str] = Field(default=None, max_length=255, description="书籍作者")
    isbn: Optional[str] = Field(default=None, min_length=10, max_length=13, description="书籍ISBN")
    publisher: Optional[str] = Field(default=None, max_length=255, description="书籍出版社")
    publish_date: Optional[date] = Field(default=None, description="书籍出版日期")
    cover_url: Optional[str] = Field(default=None, max_length=500, description="书籍封面图片URL")
    summary: Optional[str] = Field(default=None, max_length=1000, description="书籍简介")
    category_id: Optional[int] = Field(default=None, description="书籍分类ID")
    search_keyword: Optional[str] = Field(default=None, max_length=255, description="触发搜索关键词")
    device_id: Optional[str] = Field(default=None, max_length=64, description="设备ID")

class PendingBookBatchDeleteRequest(BaseModel):
    """
    批量删除待审核书籍请求

    attributes:
        ids: 待删除的记录ID列表
    """
    ids: List[int] = Field(..., min_length=1, description="待删除的记录ID列表")

class PendingBookBatchReviewRequest(BaseModel):
    """
    批量审核待审核书籍请求

    attributes:
        ids: 待审核的记录ID列表
        action: 审核动作，必填，approve通过，reject驳回
        rejected_reason: 驳回原因，选填，驳回时必填，长度限制 1-500 字符
    """
    ids: List[int] = Field(..., min_length=1, description="待审核的记录ID列表")
    action: str = Field(..., pattern="^(approve|reject)$", description="审核动作：approve通过，reject驳回")
    rejected_reason: Optional[str] = Field(default=None, description="驳回原因（仅驳回时必填）")

class BatchReviewResponse(BaseModel):
    """
    批量审核操作的统计结果

    attributes:
        approved: 成功批准并迁移的记录数量
        rejected: 成功驳回的记录数量
        failed: 因冲突或状态不符而跳过的记录数量
    """
    approved: int = Field(..., description="成功批准并迁移的记录数量", mock={"mock": 5})
    rejected: int = Field(..., description="成功驳回的记录数量", mock={"mock": 2})
    failed: int = Field(..., description="因冲突或状态不符而跳过的记录数量", mock={"mock": 1})
