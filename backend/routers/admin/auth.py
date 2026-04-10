r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\admin\auth.py
@Author  : 刘欣然
@Date    : 2026-04-10 21:37:18
@Desc    : 管理员认证路由，包含登录换取 Token 及获取当前管理员信息的接口。
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime

from utils.exceptions import HttpErrMsg
from utils.deps import get_db, get_current_admin
from models.admin import Admin
from utils.security import verify_password, create_access_token
from schemas.common import ResponseModel
from utils.response import success

router = APIRouter(tags=["管理员鉴权"])

@router.post("/login", summary="管理员登录接口")
def login_for_access_token(
    request: Request,
    db: Session = Depends(get_db), 
    form_data: OAuth2PasswordRequestForm = Depends()
):
    """
    验证管理员账号密码，签发 JWT Token，并更新最后登录时间和IP。
    
    Args:
        request (Request): FastAPI 注入的请求对象，用于获取客户端 IP。
        db (Session): 通过 get_db 依赖注入的数据库连接会话。
        form_data (OAuth2PasswordRequestForm): 通过 Depends 注入的表单数据，包含 username 和 password 字段。
    
    Returns:
        dict: 包含 access_token、token_type、role 和 nickname 的字典数据。
    
    Raises:
        HTTPException: 当用户名或密码错误时抛出 400 错误；当账号被禁用时抛出 403 错误。
    """
    
    # 查找管理员
    admin = db.query(Admin).filter(Admin.username == form_data.username).first()
    
    # 验证账号密码与状态
    if not admin or not verify_password(form_data.password, admin.password_hash):
        raise HTTPException(status_code=400, detail=HttpErrMsg.LOGIN_FAILED)
    if not admin.is_active:
        raise HTTPException(status_code=403, detail=HttpErrMsg.ACCOUNT_DISABLED)

    # 更新最后登录信息
    admin.last_login_at = datetime.now()
    admin.last_login_ip = request.client.host
    db.commit()

    # 签发 Token
    access_token = create_access_token(subject=admin.username)
    
    # 直接返回扁平字典，不使用 success() 包装
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": admin.role,
        "nickname": admin.nickname
    }


@router.get("/me", summary="获取当前管理员信息", response_model=ResponseModel[dict])
def get_admin_profile(current_admin: Admin = Depends(get_current_admin)):
    """
    提取并返回当前登录的管理员信息
    
    Args:
        current_admin (Admin): 通过 get_current_admin 依赖注入获取的当前管理员实例，包含其权限信息。
    
    Returns:
        dict: 包含管理员 id、username、nickname 和 role 的字典数据。
    
    Raises:
        HTTPException: 当管理员未登录或令牌无效时抛出 401 错误；当管理员账号被禁用时抛出 403 错误。
    """
    
    return success(
        data={
            "id": current_admin.id,
            "username": current_admin.username,
            "nickname": current_admin.nickname,
            "role": current_admin.role
        }, 
        message="获取管理员信息成功"
    )