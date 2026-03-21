r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (Bookway)
@File    : backend\models\base.py
@Author  : 刘欣然
@Date    : 2026-03-21 22:32:50
@Desc    : 数据库核心基类模型。利用 SQLAlchemy 的 __abstract__ 特性封装所有表通用的底层字段。
"""

from sqlalchemy import Column, Integer, DateTime, func
from config.database import Base

class BaseModel(Base):
    """
    全数据库表通用的抽象基类。
    
    定义了所有表都必须拥有的基础字段。其他具体的业务模型（如 Device, Book）只需继承此类，即可自动拥有这些字段，极大减少样板代码。

    Attributes:
        id (int): 主键 ID，自增整数，查询效率最高。
        created_at (DateTime): 记录创建时间。
        updated_at (DateTime): 记录更新时间。

    """

    # 告诉 SQLAlchemy 这是一个抽象基类，不要在数据库里为它单独建表
    __abstract__ = True

    # 通用主键 ID (自增整数，查询最快)
    id = Column(Integer, primary_key=True, index=True, autoincrement=True, comment="主键ID")
    
    # 记录创建时间
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    
    # 记录更新时间
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="最后更新时间")