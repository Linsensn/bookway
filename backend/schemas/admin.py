r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\admin.py
@Author  : 刘欣然
@Date    : 2026-04-20 23:08:19
@Desc    : 管理员模块的数据验证与序列化契约
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

class AdminCreateRequest(BaseModel):
    """
    管理员创建请求的数据验证模型
    
    attributes:
        username: 管理员账号，必填，长度限制 2-50 字符
        password: 管理员密码，必填，长度限制至少 6 字符
        nickname: 管理员昵称，选填
        role: 管理员角色，默认为 "admin"，可选值 "admin"、"manager"、"qc"
    """
    
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)
    nickname: Optional[str] = None
    role: str = Field(default="admin", pattern="^(admin|manager|qc)$")

class AdminUpdateRequest(BaseModel):
    """
    更新管理员信息的请求体验证
    
    attributes:
        nickname: 管理员昵称，选填
        role: 管理员角色，选填
        is_active: 管理员状态，选填
    """
    nickname: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None

class AdminResponse(BaseModel):
    """
    管理员信息的响应序列化结构
    
    attributes:
        id: 管理员ID
        username: 管理员账号
        nickname: 管理员昵称
        role: 管理员角色
        is_active: 管理员状态
        created_at: 创建时间
        last_login_at: 最后登录时间
    """
    id: int
    username: str
    nickname: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)

class AdminChangePasswordRequest(BaseModel):
    """
    管理员修改密码请求的数据验证模型
    
    attributes:
        old_password: 旧密码，必填
        new_password: 新密码，必填，长度限制至少 6 字符
    """
    old_password: str = Field(..., description="当前使用的旧密码")
    new_password: str = Field(..., min_length=6, description="新设定的密码")