r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\__init__.py
@Author  : 刘欣然
@Date    : 2026-04-12 00:08:40
@Desc    : 视觉算法模块的路由定义
"""

from fastapi import APIRouter

# 导入当前目录下的各个业务路由
from . import recognize, websocket_recognize, sse_recognize, websocket_recognize_cpu
from . import test_levenshtein_api

# 创建针对 CV 模块的总 Router
cv_router = APIRouter()

# 挂载子路由
cv_router.include_router(recognize.router)
cv_router.include_router(websocket_recognize.router)
cv_router.include_router(websocket_recognize_cpu.router)
cv_router.include_router(sse_recognize.router)
cv_router.include_router(test_levenshtein_api.router)
