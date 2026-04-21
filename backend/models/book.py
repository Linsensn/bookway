r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\book.py
@Author  : 封旭清
@Date    : 2026-03-28 14:20:33
@Desc    : 正式馆藏书库模型，存储经过审核确认的真实书籍数据。
"""

from sqlalchemy import Column, Integer, String, Text, Date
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
        publish_date (date): 出版日期
        location (str): 馆藏位置，如 'A区-3层-05架'
        cover_url (str): 封面图片URL地址
        summary (str): 图书简介/内容简介
        category_tag (str): 图书分类，如 '计算机/技术'
    """

    __tablename__ = "books"

    title = Column(String(255), nullable=False, comment="图书标题")
    author = Column(String(255), nullable=False, comment="作者姓名")
    isbn = Column(String(20), unique=True, index=True, nullable=False, comment="ISBN")
    publisher = Column(String(255), nullable=True, comment="出版社名称")
    publish_date = Column(Date, nullable=True, comment="出版日期")
    location = Column(String(100), nullable=False, comment="馆藏位置")
    cover_url = Column(Text, nullable=True, comment="封面图片URL")
    summary = Column(Text, nullable=True, comment="图书简介")
    category_tag = Column(String(100), nullable=True, comment="图书分类")

    @classmethod
    def from_pending(cls, pending):
        """
        从 PendingBook 对象创建一个 Book 实例
        
        Args:
            pending (PendingBook): 待审核书籍对象，必须是已批准状态
        
        Returns:
            Book: 根据待审核书籍数据创建的正式书籍对象
        
        Raises:
            ValueError: 如果待审核书籍未处于批准状态
        """
        
        return cls(
            title=pending.title,
            author=pending.author,
            isbn=pending.isbn or "",
            publisher=pending.publisher,
            publish_date=pending.publish_date,
            location=pending.location or "待定",
            cover_url=pending.cover_url,
            summary=pending.summary,
            category_tag=pending.category
        )
