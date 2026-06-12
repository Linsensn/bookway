"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend/routers/admin.py
@Author  : 封旭清
@Date    : 2026-04-18
@Desc    : 后台管理端管理员相关接口，专职负责管理员增删改查业务。
"""

from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from crud import crud_admin
from models.admin import Admin
from schemas.admin import AdminCreateRequest, AdminUpdateRequest, AdminResponse, AdminChangePasswordRequest
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import CustomAPIException, ErrorCode
from utils.deps import get_db, get_current_admin
from utils.security import verify_password

router = APIRouter(tags=["管理员管理"])

@router.put("/password", 
            summary="修改当前管理员密码",
            response_model=ResponseModel)
async def change_password(
    password_data: AdminChangePasswordRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    修改当前登录管理员的密码
    
    Args:
        password_data (AdminChangePasswordRequest): 包含旧密码和新密码的请求体数据
        db (Session): 数据库会话，由 Depends(get_db) 提供
        current_admin (Admin): 当前登录的管理员信息，由 Depends(get_current_admin) 提供
    
    Returns:
        ResponseModel: 包含成功提示的统一响应结构
    
    Raises:
        CustomAPIException: 当旧密码验证失败时抛出
    """
    
    # 验证旧密码是否正确
    if not verify_password(password_data.old_password, current_admin.password_hash):
        raise CustomAPIException(code=ErrorCode.PASSWORD_INCORRECT)
    
    # 如果新旧密码相同，可以按需增加校验拦截
    if password_data.old_password == password_data.new_password:
        raise CustomAPIException(code=ErrorCode.NEW_PASSWORD_SAME_AS_OLD) 
        
    # 调用 CRUD 层更新密码
    crud_admin.change_admin_password(db, current_admin, password_data.new_password)
    
    return success(message="密码修改成功，建议重新登录")

@router.get("/list", 
            summary="获取管理员分页列表", 
            response_model=ResponseModel[PageResult[AdminResponse]],
            dependencies=[Depends(get_current_admin)])
async def get_admins(
    page: int = 1,
    page_size: int = 20,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    """
    获取管理员分页列表
    
    Args:
        page (int): 页码，默认为 1
        page_size (int): 每页条数，默认为 20
        db (Session): 数据库会话，由 Depends(get_db) 提供
    
    Returns:
        ResponseModel[PageResult[AdminResponse]]: 包含管理员列表和分页信息的统一响应结构
    
    Raises:
        CustomAPIException: 可能抛出数据库查询异常等
    """
    
    total, admins = crud_admin.get_admins(db, page, page_size, is_active)
    
    admin_responses = [AdminResponse.model_validate(a) for a in admins]
    page_data = PageResult[AdminResponse](list=admin_responses, total=total, page=page, page_size=page_size)
    
    return success(data=page_data.model_dump())

@router.post("/", 
            summary="创建管理员", 
            response_model=ResponseModel[AdminResponse])
async def create_admin(
    admin_data: AdminCreateRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    创建新的管理员账号
    
    Args:
        admin_data (AdminCreateRequest): 包含管理员账号、密码、昵称和角色的请求体数据
        db (Session): 数据库会话，由 Depends(get_db) 提供
        current_admin (Admin): 当前登录的管理员信息，由 Depends(get_current_admin) 提供
    
    Returns:
        ResponseModel[AdminResponse]: 包含新创建管理员信息的统一响应结构
    
    Raises:
        CustomAPIException: 当当前管理员权限不足、用户名已存在或其他数据库异常时抛出
    """
    
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)
    
    existing = crud_admin.get_admin_by_username(db, username=admin_data.username)
    if existing:
        if not existing.is_active:
            raise CustomAPIException(code=ErrorCode.ADMIN_ALREADY_DELETED)
        raise CustomAPIException(code=ErrorCode.ADMIN_ALREADY_EXISTS)
        
    new_admin = crud_admin.create_admin(db, admin_data)
    return success(data=AdminResponse.model_validate(new_admin).model_dump(), message="创建成功")

@router.get("/{admin_id}", 
            summary="获取管理员详情", 
            response_model=ResponseModel[AdminResponse], 
            dependencies=[Depends(get_current_admin)])
async def get_admin(
    admin_id: int,
    db: Session = Depends(get_db),
):
    """
    获取管理员详情
    
    Args:
        admin_id (int): 目标管理员的 ID
        db (Session): 数据库会话，由 Depends(get_db) 提供
    
    Returns:
        ResponseModel[AdminResponse]: 包含管理员信息的统一响应结构
    
    Raises:
        CustomAPIException: 当目标管理员不存在或其他数据库异常时抛出
    """
    
    admin = crud_admin.get_admin_by_id(db, admin_id)
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    return success(data=AdminResponse.model_validate(admin).model_dump(), message="查询成功")

@router.put("/{admin_id}", 
            summary="更新管理员",
            response_model=ResponseModel[AdminResponse])
async def update_admin(
    admin_id: int,
    update_data: AdminUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    更新管理员信息
    
    Args:
        admin_id (int): 目标管理员的 ID
        update_data (AdminUpdateRequest): 包含可更新字段的请求体数据
        db (Session): 数据库会话，由 Depends(get_db) 提供
        current_admin (Admin): 当前登录的管理员信息，由 Depends(get_current_admin) 提供
    
    Returns:
        ResponseModel[AdminResponse]: 包含更新后管理员信息的统一响应结构
    
    Raises:
        CustomAPIException: 当当前管理员权限不足、目标管理员不存在或其他数据库异常时抛出
    """
    
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)
    
    admin = crud_admin.get_admin_by_id(db, admin_id)
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    
    updated_admin = crud_admin.update_admin(db, admin, update_data)
    return success(data=AdminResponse.model_validate(updated_admin).model_dump(), message="更新成功")
@router.delete("/{admin_id}", 
               summary="删除管理员",
               response_model=ResponseModel[AdminResponse])
async def delete_admin(
    admin_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    删除管理员账号（软删除）
    
    Args:
        admin_id (int): 目标管理员的 ID
        db (Session): 数据库会话，由 Depends(get_db) 提供
        current_admin (Admin): 当前登录的管理员信息，由 Depends(get_current_admin) 提供
    
    Returns:
        ResponseModel[AdminResponse]: 包含被删除管理员信息的统一响应结构
    
    Raises:
        CustomAPIException: 当当前管理员权限不足、目标管理员不存在、试图删除自己或其他数据库异常时抛出
    """
    
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)
    if current_admin.id == admin_id:
        raise CustomAPIException(code=ErrorCode.CANT_DELETE_SELF)
    
    admin = crud_admin.get_admin_by_id(db, admin_id)
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    if not admin.is_active:
        raise CustomAPIException(code=ErrorCode.ADMIN_ALREADY_DELETED)
    
    deleted_admin = crud_admin.soft_delete_admin(db, admin)
    return success(data=AdminResponse.model_validate(deleted_admin).model_dump(), message="账号注销成功")

@router.post("/{admin_id}/restore", 
               summary="撤销注销(恢复)管理员",
               response_model=ResponseModel[AdminResponse])
async def restore_admin(
    admin_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    """
    撤销注销(恢复)管理员
    
    Args:
        admin_id (int): 目标管理员的 ID
        db (Session): 数据库会话，由 Depends(get_db) 提供
        current_admin (Admin): 当前登录的管理员信息，由 Depends(get_current_admin) 提供
    
    Returns:
        ResponseModel[AdminResponse]: 包含被恢复管理员信息的统一响应结构
    
    Raises:
        CustomAPIException: 当当前管理员权限不足、目标管理员不存在、目标管理员未被注销或其他数据库异常时抛出
    """
    
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)

    admin = crud_admin.get_admin_by_id(db, admin_id)
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    if admin.is_active:
        raise CustomAPIException(code=ErrorCode.ADMIN_CANT_DELETE)
    
    restored_admin = crud_admin.restore_admin(db, admin)
    return success(data=AdminResponse.model_validate(restored_admin).model_dump(), message="撤销注销成功，账号已恢复")

