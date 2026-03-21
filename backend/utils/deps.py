r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (Bookway)
@File    : backend\utils\deps.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:25:04
@Desc    : 全局依赖项定义模块，集中管理 FastAPI 应用中所有需要依赖注入的资源，如数据库连接、外部 API 客户端等。
"""

from config.database import SessionLocal

def get_db():
    """
    全局数据库会话生成器。
    采用依赖注入模式为每个 HTTP 请求分配独立的数据库 Session，并在请求结束或发生异常时自动回收连接，防止连接池溢出。
    
    Args:
        无输入参数，由 FastAPI 框架在路由调用时自动挂载。
    
    Returns:
        Session: SQLAlchemy 的同步数据库会话对象。
    
    Raises:
        SQLAlchemyError: 当 MySQL 数据库连接池耗尽或网络中断时抛出底层数据库异常。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()