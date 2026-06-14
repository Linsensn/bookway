r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\admin\pending_book.py
@Author  : 封旭清
@Date    : 2026-04-18 16:02:45
@Desc    : 后台管理端待审核书籍相关接口，包含待审核书籍的审批和驳回操作。
"""

import os
import shutil
from uuid import uuid4
from typing import Optional, List
from fastapi import APIRouter, Depends, Body, Form, File, UploadFile
from sqlalchemy.orm import Session

from crud import crud_pending_book, crud_book
from models.pending_book import PendingBookStatus
from schemas.pending_book import (
    PendingBookCreateRequest, PendingBookBatchDeleteRequest, 
    PendingBookBatchReviewRequest, BatchReviewResponse, 
    PendingBookUpdateRequest, PendingBookReviewRequest, 
    PendingBookResponse, PendingStatsResponse, ReviewResponse
)
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["待审核书籍管理"])

@router.get("/pending-books/list", 
            summary="获取待审核书籍列表",
            response_model=ResponseModel[PageResult[PendingBookResponse]],
            dependencies=[Depends(get_current_admin)])
async def get_pending_books(
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    获取待审核书籍列表，支持按状态和关键词过滤
    
    Args:
        page (int): 页码，默认为1
        page_size (int): 每页记录数，默认为20
        status (Optional[str]): 书籍状态过滤条件
        keyword (Optional[str]): 关键词搜索条件
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[PageResult[PendingBookResponse]]: 分页后的待审核书籍列表数据
    
    Raises:
        CustomAPIException: 当数据库操作异常时抛出
    """
    
    total, pending_books = crud_pending_book.get_pending_books(db, page, page_size, status, keyword)
    
    book_list = [PendingBookResponse.model_validate(b) for b in pending_books]
    page_data = PageResult[PendingBookResponse](list=book_list, total=total, page=page, page_size=page_size)
    
    return success(data=page_data.model_dump())


@router.get("/pending-books/stats", 
            summary="获取待审核数据统计",
            response_model=ResponseModel[PendingStatsResponse],
            dependencies=[Depends(get_current_admin)])
async def get_pending_stats(
    db: Session = Depends(get_db),
):
    """
    获取待审核书籍的审核统计数据
    
    Args:
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[PendingStatsResponse]: 待审核、已通过、已驳回及总数统计数据
    
    Raises:
        CustomAPIException: 当数据库操作异常时抛出
    """
    
    pending, approved, rejected = crud_pending_book.get_pending_stats(db)
    
    stats_data = PendingStatsResponse(
        pending=pending,
        approved=approved,
        rejected=rejected,
        total=pending + approved + rejected
    )
    return success(data=stats_data.model_dump())

@router.post("/pending-books/batch", 
             summary="批量添加待审核书籍",
             response_model=ResponseModel,
             dependencies=[Depends(get_current_admin)])
async def batch_add_pending_books(
    create_data_list: List[PendingBookCreateRequest],
    db: Session = Depends(get_db),
):
    """
    批量创建待审核书籍记录
    
    Args:
        create_data_list (List[PendingBookCreateRequest]): 待添加的待审核书籍数据列表
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel: 操作结果消息
    
    Raises:
        CustomAPIException: 当数据库操作异常时抛出
    """
    
    count = crud_pending_book.batch_create_pending_books(db, create_data_list)
    return success(message=f"成功批量添加 {count} 条记录")

@router.delete("/pending-books/batch", 
               summary="批量删除待审核书籍",
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def batch_delete_pending_books(
    delete_data: PendingBookBatchDeleteRequest = Body(...),
    db: Session = Depends(get_db),
):
    """
    批量删除待审核书籍记录
    
    Args:
        delete_data (PendingBookBatchDeleteRequest): 待删除的待审核书籍ID列表
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel: 操作结果消息
    
    Raises:
        CustomAPIException: 当数据库操作异常时抛出
    """
    
    count = crud_pending_book.batch_delete_pending_books(db, delete_data.ids)
    return success(message=f"成功删除 {count} 条记录")

@router.post("/pending-books/batch/review", 
             summary="批量审核待审核书籍",
             response_model=ResponseModel[BatchReviewResponse],
             dependencies=[Depends(get_current_admin)])
async def batch_review_pending_books(
    review_data: PendingBookBatchReviewRequest,
    db: Session = Depends(get_db),
):
    """
    批量审核待审核书籍，支持批量批准或驳回
    
    Args:
        review_data (PendingBookBatchReviewRequest): 批量审核参数，包含动作和驳回原因
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[BatchReviewResponse]: 批量审核结果数据
    
    Raises:
        CustomAPIException: 当请求参数或数据库操作不合法时抛出
    """
    
    if review_data.action == "reject" and not review_data.rejected_reason:
        raise CustomAPIException(code=ErrorCode.REJECTED_REASON_REQUIRED)
    
    result = crud_pending_book.batch_review_pending_books(db, review_data)
    return success(data=result, message="批量审核完成")

@router.get("/pending-books/{pending_id}", 
            summary="获取待审核书籍详情",
            response_model=ResponseModel[PendingBookResponse],
            dependencies=[Depends(get_current_admin)])
async def get_pending_book(
    pending_id: int,
    db: Session = Depends(get_db),
):
    """
    获取指定待审核书籍的详细信息

    Args:
        pending_id (int): 待审核书籍ID
        db (Session): 数据库会话依赖注入

    Returns:
        ResponseModel[PendingBookResponse]: 待审核书籍详情

    Raises:
        CustomAPIException: 当待审核书籍不存在或数据库操作异常时抛出
    """

    pending = crud_pending_book.get_pending_book_by_id(db, pending_id)
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)
    return success(data=PendingBookResponse.model_validate(pending).model_dump())
@router.put("/pending-books/{pending_id}", 
            summary="更新待审核书籍",
            response_model=ResponseModel[PendingBookResponse],
            dependencies=[Depends(get_current_admin)])
async def update_pending_book(
    pending_id: int,
    data: str = Form(...),
    cover_file: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    """
    更新指定待审核书籍的信息
    
    Args:
        pending_id (int): 待审核书籍ID
        update_data (PendingBookUpdateRequest): 待更新的书籍信息
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[PendingBookResponse]: 更新后的待审核书籍数据
    
    Raises:
        CustomAPIException: 当待审核书籍不存在或数据库操作异常时抛出
    """
    
    pending = crud_pending_book.get_pending_book_by_id(db, pending_id)
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)
    
    # 反序列化
    update_data = PendingBookUpdateRequest.model_validate_json(data)
    
    # 保存文件
    if cover_file:
        os.makedirs("uploads/pending_books/covers", exist_ok=True)
        ext = cover_file.filename.split(".")[-1]
        file_name = f"{uuid4().hex}.{ext}"
        file_path = f"uploads/pending_books/covers/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(cover_file.file, buffer)
        update_data.cover_url = f"/{file_path}"
    
    updated_pending = crud_pending_book.update_pending_book(db, pending, update_data)
    return success(data=PendingBookResponse.model_validate(updated_pending).model_dump(), message="更新成功")

@router.post("/pending-books/{pending_id}/review", 
             summary="审核待处理书籍 (批准/驳回)",
             response_model=ResponseModel[ReviewResponse],
             dependencies=[Depends(get_current_admin)])
async def review_pending_book(
    pending_id: int,
    review_data: PendingBookReviewRequest,
    db: Session = Depends(get_db),
):
    """
    审核指定待审核书籍，支持批准或驳回
    
    Args:
        pending_id (int): 待审核书籍ID
        review_data (PendingBookReviewRequest): 审核动作及驳回原因
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[ReviewResponse]: 审核结果数据
    
    Raises:
        CustomAPIException: 当待审核书籍不存在、已审核或参数校验失败时抛出
    """
    
    pending = crud_pending_book.get_pending_book_by_id(db, pending_id)
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)

    if pending.status != PendingBookStatus.PENDING:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_ALREADY_REVIEWED)

    if review_data.action == "approve":
        # 利用复用的 crud_book 检查书籍库是否已有同名 ISBN
        if pending.isbn and crud_book.get_book_by_isbn(db, pending.isbn):
            raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS)
        
        new_book = crud_pending_book.approve_pending_book(db, pending)
        return success(
            data=ReviewResponse(id=pending.id, approved_book_id=new_book.id, title=new_book.title).model_dump(),
            message="审核通过，已迁移至正式馆藏"
        )
    
    elif review_data.action == "reject":
        if not review_data.rejected_reason:
            raise CustomAPIException(code=ErrorCode.REJECTED_REASON_REQUIRED)
        
        crud_pending_book.reject_pending_book(db, pending, review_data.rejected_reason)
        return success(data=ReviewResponse(id=pending.id).model_dump(), message="已驳回")

@router.delete("/pending-books/{pending_id}", 
               summary="删除待审核书籍",
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def delete_pending_book(
    pending_id: int,
    db: Session = Depends(get_db),
):
    """
    删除指定待审核书籍记录
    
    Args:
        pending_id (int): 待审核书籍ID
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel: 操作结果消息
    
    Raises:
        CustomAPIException: 当待审核书籍不存在或数据库操作异常时抛出
    """
    
    pending = crud_pending_book.get_pending_book_by_id(db, pending_id)
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)

    crud_pending_book.delete_pending_book(db, pending)
    return success(message="删除成功")

@router.post("/pending-books", 
             summary="添加单个待审核书籍",
             response_model=ResponseModel[PendingBookResponse],
             dependencies=[Depends(get_current_admin)])
async def add_pending_book(
    data: str = Form(...),
    cover_file: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    """
    添加单个待审核书籍记录
    
    Args:
        create_data (PendingBookCreateRequest): 待审核书籍创建数据
        db (Session): 数据库会话依赖注入
    
    Returns:
        ResponseModel[PendingBookResponse]: 新创建的待审核书籍数据
    
    Raises:
        CustomAPIException: 当数据库操作异常时抛出
    """
    
    # 反序列化
    create_data = PendingBookCreateRequest.model_validate_json(data)
    
    # 保存文件
    if cover_file:
        os.makedirs("uploads/pending_books/covers", exist_ok=True)
        ext = cover_file.filename.split(".")[-1]
        file_name = f"{uuid4().hex}.{ext}"
        file_path = f"uploads/pending_books/covers/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(cover_file.file, buffer)
        create_data.cover_url = f"/{file_path}"
        
    new_pending = crud_pending_book.create_pending_book(db, create_data)
    return success(data=PendingBookResponse.model_validate(new_pending).model_dump(), message="添加成功")

