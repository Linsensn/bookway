r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\admin\__init__.py
@Author  : 刘欣然
@Date    : 2026-04-10 21:37:58
@Desc    : 管理员模块路由初始化
"""


from fastapi import APIRouter
# 导入同级目录下的路由模块
from . import auth

# 创建一个专门针对 admin 模块的总 Router
admin_router = APIRouter()

# 把细分的路由挂载到总路由上
admin_router.include_router(auth.router, prefix="/auth", tags=["管理员鉴权"])
