r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\llm\__init__.py
@Author  : 刘欣然
@Date    : 2026-06-10 20:29:30
@Desc    : 大模型推荐模块的路由定义
"""

from fastapi import APIRouter

from . import recommend

llm_router = APIRouter()

# 挂载子路由
llm_router.include_router(recommend.router)
