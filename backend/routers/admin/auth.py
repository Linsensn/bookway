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
from pydantic import BaseModel, Field

from crud import crud_admin
from models.admin import Admin
from schemas.common import ResponseModel
from utils.response import success
from utils.exceptions import HttpErrMsg
from utils.deps import get_db, get_current_admin
from utils.security import verify_password, create_access_token

router = APIRouter(tags=["管理员后台"])

class ChangePasswordRequest(BaseModel):
    """
    修改密码请求的数据验证模型
    
    attributes:
        old_password: 原密码，必填
        new_password: 新密码，必填，长度限制至少 6 字符
    """
    old_password: str = Field(..., description="原密码")
    new_password: str = Field(..., min_length=6, description="新密码，至少6位")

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
    
    # 调用 CRUD 层查询管理员
    admin = crud_admin.get_admin_by_username(db, username=form_data.username)
    
    # 鉴权失败由路由层拦截
    if not admin or not verify_password(form_data.password, admin.password_hash):
        raise HTTPException(status_code=400, detail=HttpErrMsg.LOGIN_FAILED)
    if not admin.is_active:
        raise HTTPException(status_code=403, detail=HttpErrMsg.ACCOUNT_DISABLED)

    # 调用 CRUD 层更新信息
    crud_admin.update_last_login(db, admin, ip=request.client.host)

    # 签发 Token 并响应
    access_token = create_access_token(subject=admin.username)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": admin.role,
        "nickname": admin.nickname
    }

@router.post("/logout", 
             summary="管理员登出接口", 
             response_model=ResponseModel,
             dependencies=[Depends(get_current_admin)])
def logout():
    """
    管理员登出接口。
    
    机制说明：
    由于采用无状态的 JWT 鉴权，真正的登出销毁动作由前端清除本地 Token 完成。
    后端此处利用 Depends(get_current_admin) 进行鉴权拦截，确保只有已登录的合法请求才能调用，并返回标准成功标识。
    后续业务实现严格登出（如强制踢下线、Token 主动失效），在此处将当前 Token 加入 Redis 黑名单。
    """
    # 目前仅做拦截验证，前端收到 200 成功响应后，自行清空缓存跳转登录页
    return success(message="登出成功，欢迎下次回来")

@router.post("/password", 
             summary="修改密码接口", 
             response_model=ResponseModel,
             dependencies=[Depends(get_current_admin)])
def change_password(
    request: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    修改当前登录管理员的密码。
    
    Args:
        request (ChangePasswordRequest): 修改密码请求数据，包含原密码和新密码
        db (Session): 数据库会话
        current_admin (Admin): 当前登录的管理员对象
    
    Returns:
        ResponseModel: 包含操作结果的响应
    
    Raises:
        HTTPException: 当原密码错误时抛出 400 错误
    """
    success_flag = crud_admin.change_admin_password(db, current_admin, request.old_password, request.new_password)
    
    if not success_flag:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    return success(message="密码修改成功")
