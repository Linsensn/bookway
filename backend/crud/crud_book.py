r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\crud_book.py
@Author  : 刘欣然
@Date    : 2026-05-04 22:33:25
@Desc    : 书籍相关数据访问操作
"""

from sqlalchemy.orm import Session
from sqlalchemy import desc, cast, String
from typing import Optional

from models.book import Book
from models.category import Category
from schemas.book import BookCreateRequest, BookUpdateRequest

def get_book_by_id(db: Session, book_id: int) -> Optional[Book]:
    """
    根据书籍 ID 获取单一书籍详情
    
    Args:
        db (Session): 数据库会话对象
        book_id (int): 书籍 ID
    
    Returns:
        Optional[Book]: 如果找到书籍则返回 Book 对象，否则返回 None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    return db.query(Book).filter(Book.id == book_id).first()

def get_book_by_isbn(db: Session, isbn: str, exclude_id: Optional[int] = None) -> Optional[Book]:
    """
    根据 ISBN 获取书籍详情，支持排除特定 ID 的书籍（用于更新时检查唯一性）
    
    Args:
        db (Session): 数据库会话对象
        isbn (str): 书籍 ISBN 号
        exclude_id (Optional[int]): 可选的书籍 ID，用于排除该 ID 的书籍（如更新时检查唯一性）
    
    Returns:
        Optional[Book]: 如果找到书籍则返回 Book 对象，否则返回 None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    query = db.query(Book).filter(Book.isbn == isbn)
    if exclude_id is not None:
        query = query.filter(Book.id != exclude_id)
    return query.first()

def get_books(db: Session, page: int, page_size: int, keyword: Optional[str] = None, category: Optional[str] = None):
    """
    获取书籍列表，支持分页、关键词搜索和分类过滤
    
    Args:
        db (Session): 数据库会话对象
        page (int): 页码
        page_size (int): 每页条数
        keyword (Optional[str]): 搜索关键词
        category (Optional[str]): 分类名称

    Returns:
        Tuple[int, List[Book]]: 返回书籍总数和当前页的书籍列表

    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    query = db.query(Book)
    
    if keyword:
        keyword = keyword.strip()
    if keyword:
        query = query.filter(
            (cast(Book.id, String).contains(keyword)) |
            (Book.title.contains(keyword)) |
            (Book.author.contains(keyword)) |
            (Book.publisher.contains(keyword)) |
            (Book.isbn.contains(keyword))
        )
    # 连表过滤 category
    if category:
        query = query.outerjoin(Book.category).filter(Category.name == category)
        
    total = query.count()
    books = query.order_by(desc(Book.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    return total, books

def create_book(db: Session, book_data: BookCreateRequest) -> Book:
    """
    创建新书籍记录
    
    Args:
        db (Session): 数据库会话对象
        book_data (BookCreateRequest): 书籍创建数据
    
    Returns:
        Book: 返回创建成功的书籍对象
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    new_book = Book(**book_data.model_dump())
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book

def update_book(db: Session, book: Book, update_data: BookUpdateRequest) -> Book:
    """
    更新书籍信息

    Args:
        db (Session): 数据库会话对象
        book (Book): 要更新的书籍对象
        update_data (BookUpdateRequest): 更新数据

    Returns:
        Book: 更新后的书籍对象

    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(book, key, value)
    db.commit()
    db.refresh(book)
    return book

def delete_book(db: Session, book: Book):
    """
    删除书籍记录

    Args:
        db (Session): 数据库会话对象
        book (Book): 要删除的书籍对象

    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    db.delete(book)
    db.commit()

def get_book_by_title_exact(db: Session, title: str) -> Optional[Book]:
    """
    [检索引擎专用] 根据书名进行 100% 精确匹配
    """
    return db.query(Book).filter(Book.title == title).first()

def get_all_books_basic_info(db: Session):
    """
    [检索引擎专用] 仅拉取用于 Levenshtein 模糊计算的必要字段
    """
    return db.query(Book.id, Book.title, Book.author, Book.publisher).all()