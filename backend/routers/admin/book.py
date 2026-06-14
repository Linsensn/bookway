"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend/routers/book.py
@Author  : 封旭清
@Date    : 2026-04-18
@Desc    : 后台管理端书籍相关接口，包含书籍的增删改查。
"""

import os
import shutil
from uuid import uuid4
from typing import Optional
from fastapi import APIRouter, Depends, Form, File, UploadFile
from sqlalchemy.orm import Session

from crud import crud_book
from schemas.book import BookCreateRequest, BookUpdateRequest, BookResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["书籍管理"])

@router.get("/books/list", 
            summary="获取书籍列表",
            response_model=ResponseModel[PageResult[BookResponse]],
            dependencies=[Depends(get_current_admin)])
async def get_books(
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    获取书籍列表，支持分页和关键词、分类筛选。
    
    Args:
        page (int): 页码，从1开始，默认1。
        page_size (int): 每页数量，默认20。
        keyword (Optional[str]): 关键词，用于搜索书籍标题或作者。
        category (Optional[str]): 分类，用于筛选书籍分类。
        db (Session): 数据库会话。
    
    Returns:
        ResponseModel[PageResult[BookResponse]]: 包含书籍列表的分页结果，包括总数、当前页数据和分页信息。
    
    Raises:
        无
    """
    
    total, books = crud_book.get_books(db, page, page_size, keyword, category)
    
    book_list = [BookResponse.model_validate(b) for b in books]
    page_data = PageResult[BookResponse](list=book_list, total=total, page=page, page_size=page_size)
    
    return success(data=page_data.model_dump())


@router.post("/books", 
             summary="创建书籍",
             response_model=ResponseModel[BookResponse],
             dependencies=[Depends(get_current_admin)])
async def create_book(
    data: str = Form(...),
    cover_file: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    # 将前端传来的 JSON 字符串反序列化为 Pydantic 模型
    book_data = BookCreateRequest.model_validate_json(data)
    
    # 处理图片文件保存
    if cover_file:
        os.makedirs("uploads/books/covers", exist_ok=True) # 确保目录存在
        ext = cover_file.filename.split(".")[-1]
        file_name = f"{uuid4().hex}.{ext}"
        file_path = f"uploads/books/covers/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(cover_file.file, buffer)
        book_data.cover_url = f"/{file_path}" # 将路径存入模型中

    if crud_book.get_book_by_isbn(db, isbn=book_data.isbn):
        raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS)
    
    new_book = crud_book.create_book(db, book_data)
    return success(data=BookResponse.model_validate(new_book).model_dump(), message="创建成功")

@router.get("/books/{book_id}", 
            summary="获取书籍详情",
            response_model=ResponseModel[BookResponse],
            dependencies=[Depends(get_current_admin)])
async def get_book(
    book_id: int,
    db: Session = Depends(get_db),
):
    """
    获取指定 ID 的书籍详情。
    
    Args:
        book_id (int): 书籍ID，唯一标识符。
        db (Session): 数据库会话。
    
    Returns:
        ResponseModel[BookResponse]: 包含书籍详细信息的响应模型，包括书籍的所有属性。
    
    Raises:
        CustomAPIException: 当书籍不存在时抛出 BOOK_NOT_EXISTS 异常。
    """
    
    book = crud_book.get_book_by_id(db, book_id)
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    return success(data=BookResponse.model_validate(book).model_dump())


@router.put("/books/{book_id}", 
            summary="更新书籍",
            response_model=ResponseModel[BookResponse],
            dependencies=[Depends(get_current_admin)])
async def update_book(
    book_id: int,
    data: str = Form(...),
    cover_file: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    """
    更新指定 ID 的书籍信息。

    Args:
        book_id (int): 要更新的书籍 ID。
        update_data (BookUpdateRequest): 更新的内容，仅包含需要修改的字段。
        db (Session): 数据库会话。

    Returns:
        ResponseModel[BookResponse]: 包含更新后书籍信息的响应模型，包括所有最新的书籍属性。

    Raises:
        CustomAPIException: 当书籍不存在时抛出 BOOK_NOT_EXISTS 异常；
                            当新的 ISBN 已被其他书籍占用时抛出 BOOK_ALREADY_EXISTS 异常。
    """
    book = crud_book.get_book_by_id(db, book_id)
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    
    # 反序列化
    update_data = BookUpdateRequest.model_validate_json(data)
    
    # 处理图片文件保存
    if cover_file:
        os.makedirs("uploads/books/covers", exist_ok=True)
        ext = cover_file.filename.split(".")[-1]
        file_name = f"{uuid4().hex}.{ext}"
        file_path = f"uploads/books/covers/{file_name}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(cover_file.file, buffer)
        update_data.cover_url = f"/{file_path}"
    
    if update_data.isbn is not None:
        if crud_book.get_book_by_isbn(db, isbn=update_data.isbn, exclude_id=book_id):
            raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS)
    
    updated_book = crud_book.update_book(db, book, update_data)
    return success(data=BookResponse.model_validate(updated_book).model_dump(), message="更新成功")

@router.delete("/books/{book_id}", 
               summary="删除书籍",
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
):
    """
    删除指定 ID 的书籍。

    Args:
        book_id (int): 要删除的书籍 ID。
        db (Session): 数据库会话。

    Returns:
        ResponseModel: 删除成功的响应模型，包含成功信息。

    Raises:
        CustomAPIException: 当书籍不存在时抛出 BOOK_NOT_EXISTS 异常。
    """
    book = crud_book.get_book_by_id(db, book_id)
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    
    crud_book.delete_book(db, book)
    return success(message="删除成功")