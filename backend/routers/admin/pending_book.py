"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend/routers/pending_book.py
@Author  : 封旭清
@Date    : 2026-04-18
@Desc    : 后台管理端待审核书籍相关接口，包含待审核书籍的审批和驳回操作。
"""

from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from models.pending_book import PendingBook, PendingBookStatus
from models.book import Book
from schemas.pending_book import (
    PendingBookUpdateRequest, 
    PendingBookReviewRequest, 
    PendingBookResponse, 
    PendingStatsResponse, 
    ReviewResponse
)
from schemas.common import ResponseModel, PageResult

from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["待审核书籍管理"])

@router.get("/pending-books", 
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
    query = db.query(PendingBook)
    
    if status:
        query = query.filter(PendingBook.status == PendingBookStatus(status))
    
    if keyword:
        query = query.filter(
            (PendingBook.title.contains(keyword)) |
            (PendingBook.search_keyword.contains(keyword))
        )
    
    total = query.count()
    # 按提交时间倒序
    pending_books = query.order_by(PendingBook.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    # ORM 对象自动转 Pydantic 模型
    book_list = [PendingBookResponse.model_validate(b) for b in pending_books]
    
    page_data = PageResult[PendingBookResponse](
        list=book_list,
        total=total,
        page=page,
        page_size=page_size
    )
    
    return success(data=page_data.model_dump())


@router.get("/pending-books/stats", 
            summary="获取待审核数据统计",
            response_model=ResponseModel[PendingStatsResponse],
            dependencies=[Depends(get_current_admin)])
async def get_pending_stats(
    db: Session = Depends(get_db),
):
    pending_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.PENDING).count()
    approved_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.APPROVED).count()
    rejected_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.REJECTED).count()
    
    stats_data = PendingStatsResponse(
        pending=pending_count,
        approved=approved_count,
        rejected=rejected_count,
        total=pending_count + approved_count + rejected_count
    )
    
    return success(data=stats_data.model_dump())

@router.get("/pending-books/{pending_id}", 
            summary="获取待审核书籍详情",
            response_model=ResponseModel[PendingBookResponse],
            dependencies=[Depends(get_current_admin)])
async def get_pending_book(
    pending_id: int,
    db: Session = Depends(get_db),
):
    pending = db.query(PendingBook).filter(PendingBook.id == pending_id).first()
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)
    
    return success(data=PendingBookResponse.model_validate(pending).model_dump())

@router.put("/pending-books/{pending_id}", 
            summary="更新待审核书籍",
            response_model=ResponseModel[PendingBookResponse],
            dependencies=[Depends(get_current_admin)])
async def update_pending_book(
    pending_id: int,
    update_data: PendingBookUpdateRequest,
    db: Session = Depends(get_db),
):
    pending = db.query(PendingBook).filter(PendingBook.id == pending_id).first()
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)
    
    # 自动过滤未传字段，使用字典动态更新
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(pending, key, value)
    
    db.commit()
    db.refresh(pending)
    
    return success(
        data=PendingBookResponse.model_validate(pending).model_dump(),
        message="更新成功"
    )

@router.post("/pending-books/{pending_id}/review", 
             summary="审核待处理书籍 (批准/驳回)",
             response_model=ResponseModel[ReviewResponse],
             dependencies=[Depends(get_current_admin)])
async def review_pending_book(
    pending_id: int,
    review_data: PendingBookReviewRequest,
    db: Session = Depends(get_db),
):
    pending = db.query(PendingBook).filter(PendingBook.id == pending_id).first()
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)

    if pending.status != PendingBookStatus.PENDING:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_ALREADY_REVIEWED)

    # 批准逻辑
    if review_data.action == "approve":
        if pending.isbn:
            existing_book = db.query(Book).filter(Book.isbn == pending.isbn).first()
            if existing_book:
                raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS, message="已存在相同 ISBN 的书籍，无法批准")
        
        new_book = Book.from_pending(pending)

        db.add(new_book)
        pending.status = PendingBookStatus.APPROVED
        db.commit()
        db.refresh(new_book)
        
        return success(
            data=ReviewResponse(
                id=pending.id, 
                approved_book_id=new_book.id, 
                title=new_book.title
            ).model_dump(),
            message="审核通过，已迁移至正式馆藏"
        )
    
    # 驳回逻辑
    elif review_data.action == "reject":
        if not review_data.rejected_reason:
            raise CustomAPIException(code=ErrorCode.REJECTED_REASON_REQUIRED)
        
        pending.status = PendingBookStatus.REJECTED
        pending.rejected_reason = review_data.rejected_reason
        db.commit()
        
        return success(data=ReviewResponse(id=pending.id).model_dump(), message="已驳回")


@router.delete("/pending-books/{pending_id}", 
               summary="删除待审核书籍",
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def delete_pending_book(
    pending_id: int,
    db: Session = Depends(get_db),
):
    pending = db.query(PendingBook).filter(PendingBook.id == pending_id).first()
    if not pending:
        raise CustomAPIException(code=ErrorCode.PENDING_BOOK_NOT_EXISTS)

    db.delete(pending)
    db.commit()
    
    return success(message="删除成功")