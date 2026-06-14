r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\device\device_search_log.py
@Author  : 刘欣然
@Date    : 2026-06-14 17:56:55
@Desc    : 设备端搜索日志查询接口，加入数据隔离，仅允许获取本设备的检索记录。
"""

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session
from typing import Optional

from crud import crud_search_log
from schemas.schema_search_log import SearchLogResponse, SearchLogCreateRequest
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db

router = APIRouter(tags=["用户端"])

@router.get("/search-logs/list", 
            summary="获取我的搜索历史列表", 
            response_model=ResponseModel[PageResult[SearchLogResponse]])
async def get_my_search_logs(
    page: int = 1, 
    page_size: int = 20, 
    is_success: Optional[bool] = None,
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于数据隔离"
    ),
    db: Session = Depends(get_db)
):
    """
    用户端：获取当前设备的搜索日志列表。
    """
    
    total, logs = crud_search_log.get_logs(db, page, page_size, x_device_id, is_success)
    
    page_data = PageResult[SearchLogResponse](
        list=[SearchLogResponse.model_validate(log) for log in logs], 
        total=total, 
        page=page, 
        page_size=page_size
    )
    return success(data=page_data.model_dump())

@router.post("/search-logs", 
             summary="新增搜索日志", 
             response_model=ResponseModel[SearchLogResponse])
async def create_my_search_log(
    request: SearchLogCreateRequest,
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于安全校验"
    ),
    db: Session = Depends(get_db)
):
    """
    用户端：主动上报并新增一条搜索日志。
    """
    # 防止恶意请求伪造别人的 device_id 写入日志
    if request.device_id != x_device_id:
        raise CustomAPIException(code=ErrorCode.BUSINESS_PARAM_ERROR, message="设备标识不一致")
        
    new_log = crud_search_log.create_search_log(db, request)
    return success(data=SearchLogResponse.model_validate(new_log).model_dump())

@router.delete("/search-logs/{log_id}", 
               summary="删除我的搜索历史", 
               response_model=ResponseModel)
async def delete_my_search_log(
    log_id: int, 
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于越权校验"
    ),
    db: Session = Depends(get_db)
):
    """
    用户端：删除当前设备的某条指定搜索日志。
    """
    # 查出该条日志
    log = crud_search_log.get_log_by_id(db, log_id)
    if not log:
        raise CustomAPIException(code=ErrorCode.SEARCH_LOG_NOT_FOUND)
        
    if log.device_id != x_device_id:
        raise CustomAPIException(code=ErrorCode.DEVICE_FORBIDDEN_ACCESS)
        
    crud_search_log.delete_search_log(db, log)
    return success(message="日志删除成功")
