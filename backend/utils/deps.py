r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\deps.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:25:04
@Desc    : 全局依赖项定义模块，集中管理 FastAPI 应用中所有需要依赖注入的资源，如数据库连接、外部 API 客户端等。
"""

from config.database import SessionLocal
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from config.settings import settings
from models.admin import Admin
from utils.exceptions import HttpErrMsg 

# 定义 OAuth2 的 Token 接收入口
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/admin/login")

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

def get_current_admin(db: SessionLocal = Depends(get_db), token: str = Depends(oauth2_scheme)) -> Admin:
    """
    管理员鉴权依赖函数。

    拦截并解析请求头中的 Bearer Token，校验其有效性，并从数据库中提取当前管理员实例。
    
    Args:
        db (SessionLocal): 通过依赖注入获取的数据库会话对象。
        token (str): 从请求头中提取的 JWT 访问令牌，由 OAuth2PasswordBearer 提供。
    
    Returns:
        Admin: 当前登录的管理员账号实例，包含其权限信息。
    
    Raises:
        HTTPException: 当令牌无效、过期或对应管理员账号被禁用时，抛出 401 或 403 错误以拒绝访问。
    """
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=HttpErrMsg.UNAUTHORIZED,
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # 解码 JWT
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    # 查询数据库匹配该管理员
    admin = db.query(Admin).filter(Admin.username == username).first()
    if admin is None:
        raise credentials_exception
        
    # 校验账号是否被封禁
    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, 
            detail=HttpErrMsg.ACCOUNT_DISABLED)
        
    return admin