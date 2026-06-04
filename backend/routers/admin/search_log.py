from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from crud import crud_search_log
from schemas.search_log import SearchLogResponse, SearchLogStatsResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["搜索日志管理"])

@router.get("/search-logs", summary="获取搜索日志列表", response_model=ResponseModel[PageResult[SearchLogResponse]], dependencies=[Depends(get_current_admin)])
async def get_search_logs(
    page: int = 1, 
    page_size: int = 20, 
    device_id: Optional[str] = None,
    is_success: Optional[bool] = None,
    result_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取搜索日志列表，支持分页和多维度筛选

    Args:
        page (int): 页码，默认值为 1，用于分页查询
        page_size (int): 每页数据条数，默认值为 20
        device_id (Optional[str]): 设备 ID，按设备过滤搜索日志
        is_success (Optional[bool]): 是否命中结果，按成功或失败过滤
        result_type (Optional[str]): 搜索结果类型，按类型过滤
        db (Session): 数据库会话

    Returns:
        ResponseModel[PageResult[SearchLogResponse]]

    Raises:
        None: 本函数不直接抛出业务异常
    """
    total, logs = crud_search_log.get_logs(db, page, page_size, device_id, is_success, result_type)
    page_data = PageResult[SearchLogResponse](
        list=[SearchLogResponse.model_validate(log) for log in logs], 
        total=total, page=page, page_size=page_size
    )
    return success(data=page_data.model_dump())

@router.get("/search-logs/stats", summary="获取检索统计大盘", response_model=ResponseModel[SearchLogStatsResponse], dependencies=[Depends(get_current_admin)])
async def get_search_log_stats(db: Session = Depends(get_db)):
    """
    获取搜索日志统计数据，用于管理员后台大盘展示

    Args:
        db (Session): 数据库会话

    Returns:
        ResponseModel[SearchLogStatsResponse]

    Raises:
        None: 本函数不直接抛出业务异常
    """
    stats = crud_search_log.get_stats(db)
    # 直接验证拼装好的字典是否符合 Pydantic 模型
    return success(data=SearchLogStatsResponse(**stats).model_dump())

@router.get("/search-logs/{log_id}", summary="获取搜索日志详情", response_model=ResponseModel[SearchLogResponse], dependencies=[Depends(get_current_admin)])
async def get_search_log(log_id: int, db: Session = Depends(get_db)):
    log = crud_search_log.get_log_by_id(db, log_id)
    if not log:
        raise CustomAPIException(code=ErrorCode.NOT_FOUND, message="日志记录不存在")
    return success(data=SearchLogResponse.model_validate(log).model_dump())