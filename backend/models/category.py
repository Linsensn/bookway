r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\category.py
@Author  : 刘欣然
@Date    : 2026-05-06 10:42:17
@Desc    : 定义书籍分类模型，维护分类信息并关联对应书籍
"""

from sqlalchemy import Column, String
from models.base import BaseModel
from sqlalchemy.orm import relationship

class Category(BaseModel):
    """
    书籍分类表。

    存储图书分类信息，便于用户检索和大模型语义理解。由管理员维护，分类名称需唯一。

    attributes:
        name (str): 分类名称，长度限制 1-50 字符，必须唯一
    """
    __tablename__ = "categories"

    name = Column(String(50), unique=True, nullable=False, comment="分类名称")
    
    # 建立反向关联，方便通过分类直接查询下属书籍
    books = relationship("Book", back_populates="category")
    pending_books = relationship("PendingBook", back_populates="category")