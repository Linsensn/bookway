"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend/routers/book.py
@Author  : 封旭清
@Date    : 2026-04-18
@Desc    : 后台管理端书籍相关接口，包含书籍的增删改查。
"""

from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc

from models.book import Book
from schemas.book import BookCreateRequest, BookUpdateRequest, BookResponse, CategoryListResponse
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["书籍管理"])

@router.get("/books", 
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
    query = db.query(Book)
    
    # 动态条件拼接
    if keyword:
        query = query.filter(
            (Book.title.contains(keyword)) | 
            (Book.author.contains(keyword)) |
            (Book.isbn.contains(keyword))
        )
    
    if category:
        query = query.filter(Book.category_tag == category)
    
    total = query.count()
    
    # 倒序排列，新添加的书籍优先展示
    books = query.order_by(desc(Book.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    
    # ORM 对象转 Pydantic 模型
    book_list = [BookResponse.model_validate(b) for b in books]
    
    # 组装分页契约
    page_data = PageResult[BookResponse](
        list=book_list,
        total=total,
        page=page,
        page_size=page_size
    )
    
    # 序列化并返回
    return success(data=page_data.model_dump())


@router.post("/books", 
             summary="创建书籍",
             response_model=ResponseModel[BookResponse],
             dependencies=[Depends(get_current_admin)])
async def create_book(
    book_data: BookCreateRequest,
    db: Session = Depends(get_db),
):
    existing = db.query(Book).filter(Book.isbn == book_data.isbn).first()
    if existing:
        raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS)
    
    # 字典解包创建 ORM 对象
    new_book = Book(**book_data.model_dump())
    
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    
    # 利用 Pydantic 补齐字段返回
    return success(
        data=BookResponse.model_validate(new_book).model_dump(),
        message="创建成功"
    )


@router.get("/books/categories", 
            summary="获取书籍分类列表",
            response_model=ResponseModel[CategoryListResponse],
            dependencies=[Depends(get_current_admin)])
async def get_categories(
    db: Session = Depends(get_db),
):
    # 获取非空的去重分类标签
    categories = db.query(Book.category_tag).distinct().filter(Book.category_tag.isnot(None)).all()
    category_list = [c[0] for c in categories]
    
    return success(data=CategoryListResponse(categories=category_list).model_dump())


@router.get("/books/{book_id}", 
            summary="获取书籍详情",
            response_model=ResponseModel[BookResponse],
            dependencies=[Depends(get_current_admin)])
async def get_book(
    book_id: int,
    db: Session = Depends(get_db),
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    
    return success(data=BookResponse.model_validate(book).model_dump())


@router.put("/books/{book_id}", 
            summary="更新书籍",
            response_model=ResponseModel[BookResponse],
            dependencies=[Depends(get_current_admin)])
async def update_book(
    book_id: int,
    update_data: BookUpdateRequest,
    db: Session = Depends(get_db),
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    
    # 校验 ISBN 是否被其他书籍占用
    if update_data.isbn is not None:
        existing = db.query(Book).filter(Book.isbn == update_data.isbn, Book.id != book_id).first()
        if existing:
            raise CustomAPIException(code=ErrorCode.BOOK_ALREADY_EXISTS)
    
    # 动态更新，exclude_unset=True 会自动过滤掉前端没有传的选填字段
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(book, key, value)
    
    db.commit()
    db.refresh(book)
    
    return success(
        data=BookResponse.model_validate(book).model_dump(),
        message="更新成功"
    )

@router.delete("/books/{book_id}", 
               summary="删除书籍",
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise CustomAPIException(code=ErrorCode.BOOK_NOT_EXISTS)
    
    db.delete(book)
    db.commit()
    
    return success(message="删除成功")