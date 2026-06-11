r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\book.py
@Author  : 封旭清
@Date    : 2026-03-28 14:20:33
@Desc    : 正式书库模型，存储经过审核确认的真实书籍数据。
"""

from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey
from models.base import BaseModel
from sqlalchemy.orm import relationship

class Book(BaseModel):
    """
    正式书库表。

    存储经过管理员审核确认的书籍数据，是用户检索的真实数据来源。
    由 PendingBook 表中的待确认书籍审核后流转而来。

    Attributes:
        title (str): 图书标题/书名
        author (str): 作者姓名
        isbn (str): 国际标准书号，唯一索引
        publisher (str): 出版社名称
        publish_date (date): 出版日期
        cover_url (str): 封面图片URL地址
        summary (str): 图书简介/内容简介
        category_id (int): 分类ID
        category (Category): 分类对象
    """

    __tablename__ = "books"

    title = Column(String(255), nullable=False, comment="图书标题")
    author = Column(String(255), nullable=False, comment="作者姓名")
    isbn = Column(String(20), unique=True, index=True, nullable=True, comment="ISBN")
    publisher = Column(String(255), nullable=True, comment="出版社名称")
    publish_date = Column(Date, nullable=True, comment="出版日期")
    cover_url = Column(Text, nullable=True, comment="封面图片URL")
    summary = Column(Text, nullable=True, comment="图书简介")
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, comment="分类ID")
    # 建立与 Category 的关联对象
    category = relationship("Category", back_populates="books")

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
            isbn=pending.isbn or None,
            publisher=pending.publisher,
            publish_date=pending.publish_date,
            cover_url=pending.cover_url,
            summary=pending.summary,
            category_id=pending.category_id
        )
