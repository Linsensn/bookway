r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\device.py
@Author  : 刘欣然
@Date    : 2026-05-05 19:36:11
@Desc    : 设备信息的数据验证与序列化契约
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class DeviceResponse(BaseModel):
    device_id: str = Field(..., max_length=64, description="前端生成的唯一设备标识")
    os_type: Optional[str] = Field(default=None, max_length=50, description="操作系统")
    browser_type: Optional[str] = Field(default=None, max_length=50, description="浏览器环境")
    last_active_at: datetime = Field(..., description="最后活跃时间")
    created_at: datetime = Field(..., description="首次注册时间")
    class Config:
        from_attributes = True

class DeviceCreateRequest(BaseModel):
    """
    设备注册/更新的请求体验证
    """
    device_id: str = Field(..., max_length=64, description="前端生成的唯一设备标识")
    os_type: Optional[str] = Field(default=None, max_length=50, description="操作系统")
    browser_type: Optional[str] = Field(default=None, max_length=50, description="浏览器环境")
