r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\crud_pending_book.py
@Author  : 刘欣然
@Date    : 2026-05-04 22:33:50
@Desc    : 待审核书籍相关数据访问操作
"""

from sqlalchemy.orm import Session
from typing import Optional, List
from models.pending_book import PendingBook, PendingBookStatus
from models.book import Book
from schemas.pending_book import PendingBookUpdateRequest, PendingBookCreateRequest, PendingBookBatchReviewRequest, BatchReviewResponse

def get_pending_book_by_id(db: Session, pending_id: int) -> Optional[PendingBook]:
    """
    根据待审核书籍 ID 获取书籍信息
    
    Args:
        db (Session): 数据库会话对象
        pending_id (int): 待审核书籍的唯一 ID
    
    Returns:
        Optional[PendingBook]: 如果找到待审核书籍则返回 PendingBook 对象，否则返回 None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    return db.query(PendingBook).filter(PendingBook.id == pending_id).first()

def get_pending_books(db: Session, page: int, page_size: int, status: Optional[str] = None, keyword: Optional[str] = None):
    """
    获取待审核书籍列表，支持分页和筛选
    
    Args:
        db (Session): 数据库会话对象
        page (int): 页码
        page_size (int): 每页条数
        status (Optional[str]): 筛选状态
        keyword (Optional[str]): 搜索关键词
    
    Returns:
        Tuple[int, List[PendingBook]]: 返回待审核书籍总数和当前页的书籍列表
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
        
    query = db.query(PendingBook)
    if status:
        query = query.filter(PendingBook.status == PendingBookStatus(status))
    if keyword:
        keyword = keyword.strip()
    if keyword:
        if keyword.isdigit():
            query = query.filter(PendingBook.id == int(keyword))
        else:
            query = query.filter(
                (PendingBook.title.contains(keyword)) |
                (PendingBook.author.contains(keyword)) |
                (PendingBook.publisher.contains(keyword)) |
                (PendingBook.isbn.contains(keyword)) |
                (PendingBook.search_keyword.contains(keyword))
            )
    
    total = query.count()
    pending_books = query.order_by(PendingBook.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return total, pending_books

def get_pending_stats(db: Session):
    """
    获取待审核书籍统计数据
    
    Args:
        db (Session): 数据库会话对象
    
    Returns:
        Tuple[int, int, int]: 返回待审核、已批准、已驳回的书籍数量
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    pending_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.PENDING).count()
    approved_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.APPROVED).count()
    rejected_count = db.query(PendingBook).filter(PendingBook.status == PendingBookStatus.REJECTED).count()
    return pending_count, approved_count, rejected_count

def update_pending_book(db: Session, pending: PendingBook, update_data: PendingBookUpdateRequest) -> PendingBook:
    """
    更新待审核书籍信息
    
    Args:
        db (Session): 数据库会话对象
        pending (PendingBook): 待更新的待审核书籍对象
        update_data (PendingBookUpdateRequest): 更新数据
    
    Returns:
        PendingBook: 返回更新后的待审核书籍对象
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(pending, key, value)
    db.commit()
    db.refresh(pending)
    return pending

def approve_pending_book(db: Session, pending: PendingBook) -> Book:
    """
    批准后：从 PendingBook 迁移数据创建 Book，并更新 PendingBook 状态
    
    Args:
        db (Session): 数据库会话对象
        pending (PendingBook): 待批准的待审核书籍对象
    
    Returns:
        Book: 返回创建的新书籍对象
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    new_book = Book.from_pending(pending)
    db.add(new_book)
    
    pending.status = PendingBookStatus.APPROVED
    db.commit()
    db.refresh(new_book)
    return new_book

def reject_pending_book(db: Session, pending: PendingBook, rejected_reason: str) -> PendingBook:
    """
    驳回待审核书籍，更新状态和驳回原因
    
    Args:
        db (Session): 数据库会话对象
        pending (PendingBook): 待驳回的待审核书籍对象
        rejected_reason (str): 驳回原因
    
    Returns:
        PendingBook: 返回更新后的待审核书籍对象
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """

    pending.status = PendingBookStatus.REJECTED
    pending.rejected_reason = rejected_reason
    db.commit()
    db.refresh(pending)
    return pending

def delete_pending_book(db: Session, pending: PendingBook):
    """
    删除待审核书籍
    
    Args:
        db (Session): 数据库会话对象
        pending (PendingBook): 待删除的待审核书籍对象
    
    Returns:
        None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    db.delete(pending)
    db.commit()

def create_pending_book(db: Session, create_data: PendingBookCreateRequest) -> PendingBook:
    """
    创建新的待审核书籍记录
    
    Args:
        db (Session): 数据库会话对象
        create_data (PendingBookCreateRequest): 创建数据
    
    Returns:
        PendingBook: 返回创建的待审核书籍对象
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    new_pending = PendingBook(**create_data.model_dump(exclude_unset=True))
    db.add(new_pending)
    db.commit()
    db.refresh(new_pending)
    return new_pending

def batch_create_pending_books(db: Session, create_data_list: List[PendingBookCreateRequest]) -> int:
    """
    批量创建待审核书籍记录，使用 bulk_save_objects 提升性能
    
    Args:
        db (Session): 数据库会话对象
        create_data_list (List[PendingBookCreateRequest]): 创建数据列表
    
    Returns:
        int: 返回创建的书籍数量
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """

    pending_books = [PendingBook(**data.model_dump(exclude_unset=True)) for data in create_data_list]
    db.bulk_save_objects(pending_books)
    db.commit()
    return len(pending_books)

def batch_delete_pending_books(db: Session, pending_ids: List[int]) -> int:
    """
    批量删除待审核书籍记录
    
    Args:
        db (Session): 数据库会话对象
        pending_ids (List[int]): 待删除的待审核书籍 ID 列表
    
    Returns:
        int: 返回删除的书籍数量
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """

    result = db.query(PendingBook).filter(PendingBook.id.in_(pending_ids)).delete(synchronize_session=False)
    db.commit()
    return result

def batch_review_pending_books(db: Session, review_data: PendingBookBatchReviewRequest) -> dict:
    """
    批量审核待审核书籍，支持批量批准或批量驳回
    
    Args:
        db (Session): 数据库会话对象
        review_data (PendingBookBatchReviewRequest): 审核数据
    
    Returns:
        dict: 包含审核结果统计的字典，结构如 {"approved": int, "rejected": int, "failed": int}
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    pendings = db.query(PendingBook).filter(
        PendingBook.id.in_(review_data.ids),
        PendingBook.status == PendingBookStatus.PENDING
    ).all()

    if not pendings:
        return BatchReviewResponse(approved=0, rejected=0, failed=len(review_data.ids))

    approved_count = 0
    rejected_count = 0
    failed_count = 0    
    
    if review_data.action == "approve":
        # 提取本次批量操作中所有的非空 ISBN
        pending_isbns = [p.isbn for p in pendings if p.isbn]
        
        # 批量查询正式库，一次性把涉及到的 ISBN 查出来（解决 N+1 性能问题）
        existing_isbns = set()
        if pending_isbns:
            # 只查一列 isbn 提升性能，结果转换为 set 方便 O(1) 查找
            existing_books = db.query(Book.isbn).filter(Book.isbn.in_(pending_isbns)).all()
            existing_isbns = {b[0] for b in existing_books}
            
        # 记录本次批量操作内部已经处理过的 ISBN
        processed_isbns_in_batch = set()

        for pending in pendings:
            # 如果存在 ISBN，检查正式库中是否已经有这本书
            if pending.isbn and pending.isbn in existing_isbns:
                failed_count += 1
                continue # 如果冲突，跳过这本书，保留在 Pending 状态让管理员手动处理

            # 检查本次批量审批中，前面是否已经通过了相同的 ISBN
            if pending.isbn and pending.isbn in processed_isbns_in_batch:
                failed_count += 1
                continue # 内部冲突，跳过

            # 校验通过，执行迁移入库
            new_book = Book.from_pending(pending)
            db.add(new_book)
            pending.status = PendingBookStatus.APPROVED
            approved_count += 1
            
            # 缓存刚通过的 ISBN
            if pending.isbn:
                processed_isbns_in_batch.add(pending.isbn)
    else:
        for pending in pendings:
            pending.status = PendingBookStatus.REJECTED
            pending.rejected_reason = review_data.rejected_reason
            rejected_count += 1
            
    db.commit()
    return BatchReviewResponse(
        approved=approved_count,
        rejected=rejected_count,
        failed=failed_count + (len(review_data.ids) - len(pendings))
    )
