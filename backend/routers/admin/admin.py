"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend/routers/admin.py
@Author  : 封旭清
@Date    : 2026-04-18
@Desc    : 后台管理端管理员相关接口，专职负责管理员增删改查业务。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from models.admin import Admin
from schemas.admin import AdminCreateRequest, AdminUpdateRequest, AdminResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import CustomAPIException, ErrorCode
from utils.deps import get_db, get_current_admin
from utils.security import get_password_hash

router = APIRouter(tags=["管理员管理"])

@router.get("/list", 
            summary="获取管理员分页列表", 
            response_model=ResponseModel[PageResult[AdminResponse]],
            dependencies=[Depends(get_current_admin)])
async def get_admins(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """
    简述函数核心业务逻辑
    
    Args:
        param1 (type): 参数描述及业务约束
    
    Returns:
        type: 返回数据结构或业务含义
    
    Raises:
        CustomAPIException: 当触发特定状态码(如 30001)时抛出
    """
    

    # 数据库查询
    query = db.query(Admin)
    total = query.count()
    admins = query.order_by(desc(Admin.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    
    # model_validate 自动读取 ORM 对象的属性 (基于 from_attributes=True)
    admin_responses = [AdminResponse.model_validate(a) for a in admins]
    
    # 组装通用分页模型
    page_data = PageResult[AdminResponse](
        list=admin_responses,
        total=total,
        page=page,
        page_size=page_size
    )
    
    # 通过 model_dump() 将 Pydantic 对象转为字典交给 success 函数处理，确保响应结构统一
    return success(data=page_data.model_dump())

@router.post("/", 
            summary="创建管理员", 
            response_model=ResponseModel[AdminResponse])
async def create_admin(
    admin_data: AdminCreateRequest,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)
    
    existing = db.query(Admin).filter(Admin.username == admin_data.username).first()
    if existing:
        raise CustomAPIException(code=ErrorCode.ADMIN_ALREADY_EXISTS)
    # 调用 security.py 中的哈希方法
    password_hash = get_password_hash(admin_data.password)
    
    new_admin = Admin(
        username=admin_data.username,
        password_hash=password_hash,
        nickname=admin_data.nickname,
        role=admin_data.role,
        is_active=True
    )
    
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin) # 刷新后，new_admin 获取到了数据库生成的 id 和 created_at
    
    return success(
        data=AdminResponse.model_validate(new_admin).model_dump(),
        message="创建成功"
    )

@router.get("/{admin_id}", 
            summary="获取管理员详情", 
            response_model=ResponseModel[AdminResponse], 
            dependencies=[Depends(get_current_admin)])
async def get_admin(
    admin_id: int,
    db: Session = Depends(get_db),
):
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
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
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)
    
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    
    if update_data.nickname is not None:
        admin.nickname = update_data.nickname
    if update_data.role is not None:
        admin.role = update_data.role
    if update_data.is_active is not None:
        admin.is_active = update_data.is_active
    
    db.commit()
    db.refresh(admin)
    
    return success(data=AdminResponse.model_validate(admin).model_dump(), message="更新成功")

@router.delete("/{admin_id}", 
               summary="删除管理员",
               response_model=ResponseModel[AdminResponse])
async def delete_admin(
    admin_id: int,
    db: Session = Depends(get_db),
    current_admin: Admin = Depends(get_current_admin)
):
    if current_admin.role not in ["admin"]:
        raise CustomAPIException(code=ErrorCode.ADMIN_PERMISSION_DENIED)

    if current_admin.id == admin_id:
        raise CustomAPIException(code=ErrorCode.CANT_DELETE_SELF)
    
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise CustomAPIException(code=ErrorCode.ADMIN_NOT_EXISTS)
    
    db.delete(admin)
    db.commit()
    
    return success(data=AdminResponse.model_validate(admin).model_dump(), message="删除成功")
