r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\security.py
@Author  : 刘欣然
@Date    : 2026-04-10 20:48:47
@Desc    : 安全与加密工具模块，处理密码哈希校验及 JWT Token 签发。
"""


from datetime import datetime, timedelta
from typing import Union, Any
from jose import jwt
from passlib.context import CryptContext
from config.settings import settings

# 采用 bcrypt 算法进行密码哈希
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码与数据库中的哈希密码是否匹配
    
    Args:
        plain_password (str): 用户输入的明文密码
        hashed_password (str): 数据库中存储的哈希密码
    
    Returns:
        bool: 如果密码匹配则返回 True，否则返回 False

    rasies:
        无
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    生成密码的 bcrypt 哈希值
    
    Args:
        password (str): 需要生成哈希值的明文密码
    
    Returns:
        str: 生成的 bcrypt 哈希值
    
    Raises:
        无
    """
    return pwd_context.hash(password)

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    """
    生成 JWT 访问令牌，包含过期时间和主体信息
    
    Args:
        subject (Union[str, Any]): 令牌主体，通常是用户的唯一标识（如 username 或 id）
        expires_delta (timedelta, optional): 令牌的过期时间，默认为 None，表示使用全局配置中的过期时间
    
    Returns:
        str: 编码后的 JWT 字符串
    
    Raises:
        无
    """
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # 负载载荷
    to_encode = {"exp": expire, "sub": str(subject)}
    
    # 使用配置中的密钥和算法进行签名
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt