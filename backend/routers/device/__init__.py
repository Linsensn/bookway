r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\device\__init__.py
@Author  : 刘欣然
@Date    : 2026-06-14 16:23:51
@Desc    : 用户设备管理模块的路由定义
"""

from fastapi import APIRouter

# 导入当前目录下的各个业务路由
from . import device_device, device_book, device_search_log

# 创建针对用户设备管理模块的总 Router
device_router = APIRouter()

# 挂载子路由
device_router.include_router(device_device.router)
device_router.include_router(device_book.router)
device_router.include_router(device_search_log.router)
