r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\admin\device.py
@Author  : 刘欣然
@Date    : 2026-05-06 10:53:00
@Desc    : 设备管理接口，包含设备列表和设备详情查询
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from crud import crud_device
from schemas.device import DeviceResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["设备管理"])

@router.get("/devices/list", summary="获取设备列表", response_model=ResponseModel[PageResult[DeviceResponse]], dependencies=[Depends(get_current_admin)])
async def get_devices(page: int = 1, page_size: int = 20, db: Session = Depends(get_db)):
    """
    获取设备列表并返回分页结果

    Args:
        page (int): 当前页码，默认为 1
        page_size (int): 每页数量，默认为 20
        db (Session): 数据库会话依赖

    Returns:
        ResponseModel[PageResult[DeviceResponse]]: 包含分页设备列表的数据结构

    Raises:
        CustomAPIException: 当数据库访问异常或无权限时抛出
    """

    total, devices = crud_device.get_devices(db, page, page_size)
    page_data = PageResult[DeviceResponse](
        list=[DeviceResponse.model_validate(d) for d in devices], 
        total=total, page=page, page_size=page_size
    )
    return success(data=page_data.model_dump())

@router.get("/devices/{device_id}", summary="获取设备详情", response_model=ResponseModel[DeviceResponse], dependencies=[Depends(get_current_admin)])
async def get_device(device_id: str, db: Session = Depends(get_db)):
    """
    根据设备ID查询设备详情

    Args:
        device_id (str): 设备唯一标识
        db (Session): 数据库会话依赖

    Returns:
        ResponseModel[DeviceResponse]: 单个设备详情数据

    Raises:
        CustomAPIException: 当设备未找到时抛出
    """
    device = crud_device.get_device_by_id(db, device_id)
    if not device:
        raise CustomAPIException(code=ErrorCode.DEVEICE_NOT_FOUND)
    return success(data=DeviceResponse.model_validate(device).model_dump())