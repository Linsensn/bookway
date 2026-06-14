r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\crud_device.py
@Author  : 刘欣然
@Date    : 2026-05-05 19:56:33
@Desc    : 设备标识表的数据访问操作
"""

from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional, Tuple, List
from models.device import Device
from schemas.device import DeviceCreateRequest

def get_devices(db: Session, page: int, page_size: int) -> Tuple[int, List[Device]]:
    """
    获取设备列表，支持分页
    
    Args:
        db (Session): 数据库会话对象
        page (int): 页码
        page_size (int): 每页条数
    
    Returns:
        Tuple[int, List[Device]]: 返回设备总数和当前页的设备列表
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    query = db.query(Device)
    total = query.count()
    
    # 按照 last_active_at 倒序排列
    devices = query.order_by(Device.last_active_at.desc()) \
                   .offset((page - 1) * page_size) \
                   .limit(page_size) \
                   .all()
                   
    return total, devices

def get_device_by_id(db: Session, device_id: str) -> Optional[Device]:
    """
    根据设备 ID 获取设备信息
    
    Args:
        db (Session): 数据库会话对象
        device_id (str): 设备 ID

    Returns:
        Optional[Device]: 如果找到设备则返回 Device 对象，否则返回 None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    return db.query(Device).filter(Device.device_id == device_id).first()

def create_or_update_device(db: Session, device_data: DeviceCreateRequest) -> Device:
    """
    创建或更新设备信息（Upsert 逻辑）。
    如果设备 ID 已存在，则更新环境信息和最后活跃时间；如果不存在，则创建新记录。
    
    Args:
        db (Session): 数据库会话对象
        device_data (DeviceCreateRequest): 包含设备 ID 及其环境信息的请求对象
        
    Returns:
        Device: 创建或更新后的设备对象
    """
    
    # 尝试查询是否已存在该设备
    db_device = db.query(Device).filter(Device.device_id == device_data.device_id).first()
    
    if db_device:
        # 如果存在，更新环境信息和活跃时间
        if device_data.os_type:
            db_device.os_type = device_data.os_type
        if device_data.browser_type:
            db_device.browser_type = device_data.browser_type
        db_device.last_active_at = datetime.now()
    else:
        # 如果不存在，新建一条设备记录
        db_device = Device(
            device_id=device_data.device_id,
            os_type=device_data.os_type,
            browser_type=device_data.browser_type,
            last_active_at=datetime.now()
        )
        db.add(db_device)
        
    db.commit()
    db.refresh(db_device)
    
    return db_device