
r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\deps.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:25:04
@Desc    : 全局依赖项定义模块，集中管理 FastAPI 应用中所有需要依赖注入的资源。
"""

import traceback
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from config.settings import settings
from config.database import SessionLocal
from models.admin import Admin
from utils.exceptions import HttpErrMsg 

# 定义 OAuth2 的 Token 接收入口
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/admin/login")

def get_db():
    """
    全局数据库会话生成器。
    
    Args:
        无
    
    Returns:
        Session: SQLAlchemy 数据库会话对象
    
    Raises:
        无
    """
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_current_admin(db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)) -> Admin:
    """
    获取当前登录的管理员信息。
    
    Args:
        db (Session): 通过 Depends(get_db) 注入的数据库会话。
        token (str): 通过 Depends(oauth2_scheme) 注入的 JWT Token。
    
    Returns:
        Admin: 当前登录的管理员对象。
    
    Raises:
        HTTPException: 当 Token 无效、管理员不存在或账号被禁用时抛出相应的 HTTP 错误。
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
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail=HttpErrMsg.ACCOUNT_DISABLED
        )
        
    return admin