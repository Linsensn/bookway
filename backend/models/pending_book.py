r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\pending_book.py
@Author  : 封旭清
@Date    : 2026-03-28 15:23:02
@Desc    : 待确认书库模型，用于隔离大模型幻觉数据，由算法自动创建，需管理员审核后才能流转至正式馆藏。
"""

from sqlalchemy import Column, Integer, String, Text, Enum, Date, ForeignKey
from models.base import BaseModel
import enum
from sqlalchemy.orm import relationship

class PendingBookStatus(str, enum.Enum):
    """
    待确认书籍的状态枚举

    Attributes:
        PENDING: 待审核
        APPROVED: 已通过，待迁移
        REJECTED: 已驳回

    """
    PENDING = "pending"       # 待审核
    APPROVED = "approved"     # 已通过，待迁移
    REJECTED = "rejected"     # 已驳回


class PendingBook(BaseModel):
    """
    待确认书库表（幻觉隔离区）。

    用于存储大模型在语义校验过程中"无中生有"的疑似虚假书籍数据。
    这些数据需要管理员人工审核确认后才能流转至正式馆藏 books 表。

    Attributes:
        title (str): 图书标题/书名
        author (str): 作者姓名
        isbn (str): ISBN（可能为空，由大模型生成）
        publisher (str): 出版社名称
        publish_date (str): 出版日期
        cover_url (str): 封面图片URL
        summary (str): 大模型生成的图书简介
        category_id (int): 分类ID
        status (enum): 审核状态，pending/approved/rejected
        scan_count (int): 同一关键词被扫描识别的次数
        rejected_reason (str): 驳回原因
        search_keyword (str): 触发此记录的搜索关键词
        device_id (str): 触发此记录的设备ID
    """

    __tablename__ = "pending_books"

    title = Column(String(255), nullable=False, comment="图书标题")
    author = Column(String(255), nullable=True, comment="作者姓名")
    isbn = Column(String(20), nullable=True, comment="ISBN")
    publisher = Column(String(255), nullable=True, comment="出版社名称")
    publish_date = Column(Date, nullable=True, comment="出版日期")
    cover_url = Column(Text, nullable=True, comment="封面图片URL")
    summary = Column(Text, nullable=True, comment="大模型生成的简介")
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True, comment="分类ID")
    category = relationship("Category", back_populates="pending_books")
    status = Column(Enum(PendingBookStatus), default=PendingBookStatus.PENDING, comment="审核状态")
    scan_count = Column(Integer, default=1, nullable=False, comment="同一关键词被扫描识别的次数")
    rejected_reason = Column(Text, nullable=True, comment="驳回原因")
    search_keyword = Column(String(255), nullable=True, comment="触发搜索关键词")
    device_id = Column(String(64), nullable=True, index=True, comment="设备ID")
