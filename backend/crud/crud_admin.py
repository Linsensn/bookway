r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\admin.py
@Author  : 刘欣然
@Date    : 2026-05-04 22:32:17
@Desc    : 管理员相关数据访问操作
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime
from typing import Optional

from models.admin import Admin
from schemas.admin import AdminCreateRequest, AdminUpdateRequest
from utils.security import get_password_hash, verify_password

def get_admin_by_id(db: Session, admin_id: int) -> Optional[Admin]:
    """
    根据ID获取管理员信息
    
    Args:
        db (Session): 数据库会话
        admin_id (int): 管理员ID
    
    Returns:
        Optional[Admin]: 如果找到管理员则返回Admin对象，否则返回None
    """
    
    return db.query(Admin).filter(Admin.id == admin_id).first()

def get_admin_by_username(db: Session, username: str) -> Optional[Admin]:
    """
    根据用户名获取管理员信息

    Args:
        db (Session): 数据库会话
        username (str): 用户名

    Returns:
        Optional[Admin]: 如果找到管理员则返回Admin对象，否则返回None
    """
    
    return db.query(Admin).filter(Admin.username == username).first()

def get_admins(db: Session, page: int, page_size: int, is_active: Optional[bool] = None):
    """
    获取管理员列表，支持分页和状态过滤
    
    Args:
        db (Session): 数据库会话
        page (int): 页码
        page_size (int): 每页条数
        is_active (Optional[bool]): 是否仅查询活跃管理员，默认为None表示不过滤
    
    Returns:
        Tuple[int, List[Admin]]: 返回管理员总数和当前页的管理员列表
    
    Raises:
        CustomAPIException: 可能抛出数据库查询异常等
    """
    
    query = db.query(Admin)
    if is_active is not None:
        query = query.filter(Admin.is_active == is_active)
        
    total = query.count()
    admins = query.order_by(desc(Admin.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    return total, admins

def create_admin(db: Session, admin_data: AdminCreateRequest) -> Admin:
    """
    创建新管理员
    
    Args:
        db (Session): 数据库会话
        admin_data (AdminCreateRequest): 管理员创建数据
    
    Returns:
        Admin: 创建成功的管理员对象
    
    Raises:
        CustomAPIException: 当用户名已存在或其他数据库异常时抛出
    """
    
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
    db.refresh(new_admin)
    return new_admin

def update_admin(db: Session, admin: Admin, update_data: AdminUpdateRequest) -> Admin:
    """
    更新管理员信息

    Args:
        db (Session): 数据库会话
        admin (Admin): 要更新的管理员对象
        update_data (AdminUpdateRequest): 更新数据

    Returns:
        Admin: 更新后的管理员对象

    Raises:
        CustomAPIException: 当更新失败时抛出
    """
    if update_data.nickname is not None:
        admin.nickname = update_data.nickname
    if update_data.role is not None:
        admin.role = update_data.role
    if update_data.is_active is not None:
        admin.is_active = update_data.is_active
    
    db.commit()
    db.refresh(admin)
    return admin

def soft_delete_admin(db: Session, admin: Admin) -> Admin:
    """
    软删除管理员（将is_active设为False）
    
    Args:
        db (Session): 数据库会话
        admin (Admin): 要删除的管理员对象
    
    Returns:
        Admin: 已软删除的管理员对象
    
    Raises:
        CustomAPIException: 当删除失败时抛出
    """
    
    admin.is_active = False
    db.commit()
    db.refresh(admin)
    return admin

def restore_admin(db: Session, admin: Admin) -> Admin:
    """
    恢复管理员（将is_active设为True）

    Args:
        db (Session): 数据库会话
        admin (Admin): 要恢复的管理员对象

    Returns:
        Admin: 已恢复的管理员对象

    Raises:
        CustomAPIException: 当恢复失败时抛出
    """
    admin.is_active = True
    db.commit()
    db.refresh(admin)
    return admin

def update_last_login(db: Session, admin: Admin, ip: str) -> Admin:
    """
    更新管理员的最后登录时间和IP地址
    
    Args:
        db (Session): 数据库会话
        admin (Admin): 要更新的管理员对象
        ip (str): 登录IP地址

    Returns:
        Admin: 已更新登录信息的管理员对象
    
    Raises:
        CustomAPIException: 当更新失败时抛出
    """
    
    admin.last_login_at = datetime.now()
    admin.last_login_ip = ip
    db.commit()
    db.refresh(admin)
    return admin

def change_admin_password(db: Session, admin: Admin, old_password: str, new_password: str) -> bool:
    """
    修改管理员密码
    
    Args:
        db (Session): 数据库会话
        admin (Admin): 要修改密码的管理员对象
        old_password (str): 原密码
        new_password (str): 新密码

    Returns:
        bool: 修改成功返回True，原密码错误返回False
    
    Raises:
        CustomAPIException: 当更新失败时抛出
    """
    if not verify_password(old_password, admin.password_hash):
        return False
    
    admin.password_hash = get_password_hash(new_password)
    db.commit()
    db.refresh(admin)
    return True
