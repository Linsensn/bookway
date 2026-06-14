r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\device\device_device.py
@Author  : 刘欣然
@Date    : 2026-06-14 16:39:20
@Desc    : 用户端设备查询接口，免登录设计，基于浏览器缓存的 device_id 隔离。
"""

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session
from typing import Optional

from crud import crud_device
from schemas.device import DeviceResponse, DeviceCreateRequest
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db

router = APIRouter(tags=["用户端"])

@router.post("/devices", 
             summary="注册或更新设备信息", 
             response_model=ResponseModel[DeviceResponse])
async def register_device(
    request: DeviceCreateRequest,
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于安全校验"
    ),
    db: Session = Depends(get_db)
):
    """
    用户端：设备初始化注册或信息上报更新。
    前端在每次启动应用时调用此接口，上报基础环境信息，并刷新设备的最后活跃时间。
    """
    
    # 确保 Header 里的设备指纹和 Body 里面要求注册的设备指纹是一致的
    if request.device_id != x_device_id:
        raise CustomAPIException(code=ErrorCode.BUSINESS_PARAM_ERROR, message="设备标识不一致")
        
    device = crud_device.create_or_update_device(db, request)
    
    return success(data=DeviceResponse.model_validate(device).model_dump())


@router.get("/devices/{device_id}", 
            summary="获取我的设备详情", 
            response_model=ResponseModel[DeviceResponse])
async def get_my_device(
    device_id: str, 
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于防连拍限流和日志追踪。"
    ),
    db: Session = Depends(get_db),
):
    """
    用户端：根据设备ID查询设备详情。
    必须验证路径参数中的 device_id 是否与 Header 中的 X-Device-ID 一致，防止横向越权。
    """
    
    # IDOR 防护（越权访问拦截）
    # 在免登录模式下，设备仅能查看自身的信息，不能查看他人的 device_id 详情
    if device_id != x_device_id:
        raise CustomAPIException(code=ErrorCode.DEVICE_FORBIDDEN_ACCESS)
        
    device = crud_device.get_device_by_id(db, device_id)
    
    if not device:
        raise CustomAPIException(code=ErrorCode.DEVICE_NOT_FOUND)
        
    return success(data=DeviceResponse.model_validate(device).model_dump())