r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\admin.py
@Author  : 刘欣然
@Date    : 2026-03-28 00:00:00
@Desc    : 管理员账号模型，用于 PC 管理后台的身份认证与会话管理。
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime
from models.base import BaseModel


class Admin(BaseModel):
    """
    管理员账号表。

    存储 PC 管理后台的管理员账户信息，支持 JWT Token 鉴权。

    Attributes:
        username (str): 管理员用户名，用于登录
        password_hash (str): 密码哈希值（存储 bcrypt/SHA256 哈希，禁止明文）
        nickname (str): 管理员昵称/显示名
        role (str): 角色标识，'admin' | 'manager' | 'qc'
        is_active (bool): 账号是否启用
        last_login_at (datetime): 最后登录时间
        last_login_ip (str): 最后登录IP
    """

    __tablename__ = "admins"

    username = Column(String(50), unique=True, index=True, nullable=False, comment="用户名")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    nickname = Column(String(100), nullable=True, comment="昵称")
    role = Column(String(20), default="admin", comment="角色：admin/manager/qc")
    is_active = Column(Boolean, default=True, comment="是否启用")
    last_login_at = Column(DateTime(timezone=True), nullable=True, comment="最后登录时间")
    last_login_ip = Column(String(50), nullable=True, comment="最后登录IP")
