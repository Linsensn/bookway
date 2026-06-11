r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\crud_category.py
@Author  : 刘欣然
@Date    : 2026-05-05 19:38:37
@Desc    : 分类信息的数据库操作封装
"""

from sqlalchemy.orm import Session
from config.database import SessionLocal
from models.category import Category
from models.book import Book
from models.pending_book import PendingBook
from schemas.category import CategoryCreate, CategoryUpdate
from utils.exceptions import CustomAPIException, ErrorCode

def check_name_exist(db: Session, name: str, exclude_id: int = None):
    """
    检查分类名称是否已存在
    
    Args:
        db (Session): 数据库会话对象
        name (str): 分类名称
        exclude_id (int, optional): 要排除的分类 ID

    Returns:
        bool: 如果名称已存在则返回 True，否则返回 False

    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    query = db.query(Category).filter(Category.name == name)
    if exclude_id:
        query = query.filter(Category.id != exclude_id)
    return query.first() is not None

def get_categories(db: Session, page: int, page_size: int):
    """
    获取分类列表，支持分页
    
    Args:
        db (Session): 数据库会话对象
        page (int): 页码
        page_size (int): 每页条数

    Returns:
        Tuple[int, List[Category]]: 返回分类总数和当前页的分类列表

    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    total = db.query(Category).count()
    items = db.query(Category).order_by(Category.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    return total, items

def create_category(db: Session, obj_in: CategoryCreate):
    """
    创建新分类记录

    Args:
        db (Session): 数据库会话对象
        obj_in (CategoryCreate): 分类创建数据

    Returns:
        Category: 返回创建成功的分类对象

    Raises:
        CustomAPIException: 如果分类名称已存在则抛出异常
        SQLAlchemyError: 数据库操作过程中可能抛出的异常
    """
    
    if check_name_exist(db, obj_in.name):
        raise CustomAPIException(code=ErrorCode.CATEGORY_ALREADY_EXISTS)
    db_obj = Category(name=obj_in.name)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def update_category(db: Session, db_obj: Category, obj_in: CategoryUpdate):
    """
    更新分类信息

    Args:
        db (Session): 数据库会话对象
        db_obj (Category): 要更新的分类对象
        obj_in (CategoryUpdate): 更新数据

    Returns:
        Category: 返回更新后的分类对象
    
    Raises:
        CustomAPIException: 如果更新后的分类名称已存在则抛出异常
        SQLAlchemyError: 数据库操作过程中可能抛出的异常
    """
    
    if check_name_exist(db, obj_in.name, db_obj.id):
        raise CustomAPIException(code=ErrorCode.CATEGORY_ALREADY_EXISTS)
    db_obj.name = obj_in.name
    db.commit()
    db.refresh(db_obj)
    return db_obj

def delete_category(db: Session, db_obj: Category):
    """
    删除分类记录

    Args:
        db (Session): 数据库会话对象
        db_obj (Category): 要删除的分类对象

    Returns:
        bool: 删除成功返回 True，否则返回 False

    Raises:
        CustomAPIException: 如果分类被书籍引用则抛出异常
        SQLAlchemyError: 数据库操作过程中可能抛出的异常
    """
    
    # 外键级联约束，阻止删除
    if db.query(Book).filter(Book.category_id == db_obj.id).first() or \
       db.query(PendingBook).filter(PendingBook.category_id == db_obj.id).first():
        raise CustomAPIException(code=ErrorCode.CATEGORY_HAS_BOOKS)
    db.delete(db_obj)
    db.commit()

def batch_create_categories(db: Session, names: list[str]):
    """
    批量创建分类记录，自动去重已存在的名称
    
    Args:
        db (Session): 数据库会话对象
        names (list[str]): 要创建的分类名称列表

    Returns:
        int: 返回成功创建的分类数量
    
    Raises:
        SQLAlchemyError: 数据库操作过程中可能抛出的异常
    """
    
    existing_names = {c[0] for c in db.query(Category.name).filter(Category.name.in_(names)).all()}
    new_names = set(names) - existing_names
    if new_names:
        objects = [Category(name=n) for n in new_names]
        db.bulk_save_objects(objects)
        db.commit()
    return len(new_names)

def batch_delete_categories(db: Session, ids: list[int]):
    """
    批量删除分类记录，跳过被书籍引用的分类
    
    Args:
        db (Session): 数据库会话对象
        ids (list[int]): 要删除的分类 ID 列表

    Returns:
        tuple[int, int]: 返回成功删除的分类数量和被引用的分类数量

    Raises:
        CustomAPIException: 如果分类被书籍引用则抛出异常
        SQLAlchemyError: 数据库操作过程中可能抛出的异常
    """
    
    # 找出被引用的分类ID
    used_in_books = {res[0] for res in db.query(Book.category_id).filter(Book.category_id.in_(ids)).all()}
    used_in_pendings = {res[0] for res in db.query(PendingBook.category_id).filter(PendingBook.category_id.in_(ids)).all()}
    used_ids = used_in_books.union(used_in_pendings)
    
    safe_to_delete = set(ids) - used_ids
    if safe_to_delete:
        db.query(Category).filter(Category.id.in_(safe_to_delete)).delete(synchronize_session=False)
        db.commit()
    return len(safe_to_delete), len(used_ids)