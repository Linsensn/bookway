r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\device\device_book.py
@Author  : 刘欣然
@Date    : 2026-06-14 16:24:33
@Desc    : 用户端书籍查询接口，免登录设计，基于 Device-ID。
"""

from typing import Optional
from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from crud import crud_book
from schemas.book import BookResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db

router = APIRouter(tags=["用户端"])

@router.get("/books/list", 
            summary="获取书籍列表",
            response_model=ResponseModel[PageResult[BookResponse]])
async def get_books(
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于防连拍限流和日志追踪。"
    ),
    db: Session = Depends(get_db),
):
    """
    用户端：获取书籍列表，支持分页和关键词、分类筛选。
    注：此处已接收 X-Device-ID，可在中间件或此处接入限流及日志打点逻辑。
    """
    
    total, books = crud_book.get_books(db, page, page_size, keyword, category)
    
    book_list = [BookResponse.model_validate(b) for b in books]
    page_data = PageResult[BookResponse](list=book_list, total=total, page=page, page_size=page_size)
    
    return success(data=page_data.model_dump())


@router.get("/books/{book_id}", 
            summary="获取书籍详情",
            response_model=ResponseModel[BookResponse])
async def get_book(
    book_id: int,
    x_device_id: str = Header(
        ..., 
        alias="X-Device-ID", 
        description="C端设备唯一标识（UUID），用于防连拍限流和日志追踪。"
    ),
    db: Session = Depends(get_db),
):
    """
    用户端：获取指定 ID 的书籍详情。
    """
    
    book = crud_book.get_book_by_id(db, book_id)
    if not book:
        raise CustomAPIException(code=ErrorCode.DEVICE_BOOK_NOT_FOUND)
        
    return success(data=BookResponse.model_validate(book).model_dump())