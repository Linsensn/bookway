r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\book.py
@Author  : 刘欣然
@Date    : 2026-03-28 00:00:00
@Desc    : 正式馆藏书库模型，存储经过审核确认的真实书籍数据。
"""

from sqlalchemy import Column, Integer, String, Text
from models.base import BaseModel


class Book(BaseModel):
    """
    正式馆藏书库表。

    存储经过管理员审核确认的书籍数据，是用户检索的真实数据来源。
    由 PendingBook 表中的待确认书籍审核后流转而来。

    Attributes:
        title (str): 图书标题/书名
        author (str): 作者姓名
        isbn (str): 国际标准书号，唯一索引
        publisher (str): 出版社名称
        publish_date (str): 出版日期，格式如 '2024-01-01'
        location (str): 馆藏位置，如 'A区-3层-05架'
        cover_url (str): 封面图片URL地址
        summary (str): 图书简介/内容简介
        category (str): 图书分类，如 '计算机/技术'
    """

    __tablename__ = "books"

    title = Column(String(255), nullable=False, comment="图书标题")
    author = Column(String(255), nullable=False, comment="作者姓名")
    isbn = Column(String(20), unique=True, index=True, nullable=False, comment="ISBN")
    publisher = Column(String(255), nullable=True, comment="出版社名称")
    publish_date = Column(String(20), nullable=True, comment="出版日期")
    location = Column(String(100), nullable=False, comment="馆藏位置")
    cover_url = Column(Text, nullable=True, comment="封面图片URL")
    summary = Column(Text, nullable=True, comment="图书简介")
    category = Column(String(100), nullable=True, comment="图书分类")
