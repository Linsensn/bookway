r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\crud\search_log.py
@Author  : 刘欣然
@Date    : 2026-05-04 22:34:52
@Desc    : 搜索日志相关数据访问操作
"""

from sqlalchemy.orm import Session
from schemas.schema_search_log import SearchLogStatsResponse, KeywordStat, SearchLogCreateRequest
from sqlalchemy import func, desc
from typing import Optional, Tuple, List, Dict, Any
from models.search_log import SearchLog

def get_logs(
    db: Session, 
    page: int, 
    page_size: int, 
    device_id: Optional[str] = None, 
    is_success: Optional[bool] = None, 
) -> Tuple[int, List[SearchLog]]:
    """
    获取搜索日志列表，支持分页和多条件过滤
    
    Args:
        db (Session): 数据库会话对象
        page (int): 页码
        page_size (int): 每页数量
        device_id (Optional[str]): 设备 ID
        is_success (Optional[bool]): 是否成功
    
    Returns:
        Tuple[int, List[SearchLog]]: 返回总数量和搜索日志列表
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    query = db.query(SearchLog)
    
    # 动态追加过滤条件
    if device_id:
        query = query.filter(SearchLog.device_id == device_id)
    if is_success is not None:
        query = query.filter(SearchLog.is_success == is_success)
        
    total = query.count()
    
    # 按创建时间倒序排列
    logs = query.order_by(SearchLog.created_at.desc()) \
                .offset((page - 1) * page_size) \
                .limit(page_size) \
                .all()
                
    return total, logs

def get_log_by_id(db: Session, log_id: int) -> Optional[SearchLog]:
    """
    根据日志 ID 获取搜索日志详情
    
    Args:
        db (Session): 数据库会话对象
        log_id (int): 日志 ID
    
    Returns:
        Optional[SearchLog]: 返回搜索日志对象，如果不存在则返回 None
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    return db.query(SearchLog).filter(SearchLog.id == log_id).first()

def get_stats(db: Session) -> SearchLogStatsResponse:
    """
    获取搜索日志的统计信息，包括平均处理时间、成功率、大模型命中率和热门关键词
    
    Args:
        db (Session): 数据库会话对象
    
    Returns:
        SearchLogStatsResponse: 包含统计数据的响应对象，包括平均处理时间、成功率、大模型命中率和热门关键词列表
    
    Raises:
        SQLAlchemyError: 数据库查询过程中可能抛出的异常
    """
    
    total_logs = db.query(SearchLog).count()
    
    # 兜底防止除以0
    if total_logs == 0:
        return SearchLogStatsResponse(
            avg_process_time_ms=0.0,
            llm_hit_rate=0.0,
            success_rate=0.0,
            top_keywords=[]
        )

    # 计算平均处理耗时
    avg_time = db.query(func.avg(SearchLog.process_time_ms)).scalar()
    avg_process_time_ms = round(float(avg_time or 0), 2)

    # 计算成功率 (is_success = True)
    success_count = db.query(SearchLog).filter(SearchLog.is_success == True).count()
    success_rate = round((success_count / total_logs) * 100, 2)

    # 提取热门搜索词 Top 10 (按 keyword 分组统计并按数量倒序)
    top_keywords_query = (
        db.query(
            SearchLog.search_keyword, 
            func.count(SearchLog.id).label("count")
        )
        .filter(SearchLog.search_keyword.isnot(None)) # 过滤掉空关键词
        .group_by(SearchLog.search_keyword)
        .order_by(desc("count"))
        .limit(10)
        .all()
    )
    
    # 格式化为 Schema 所需的列表结构
    top_keywords = [{"keyword": row[0], "count": row[1]} for row in top_keywords_query]

    top_keywords = [
        KeywordStat(keyword=row[0], count=row[1]) 
        for row in top_keywords_query
    ]

    return SearchLogStatsResponse(
        avg_process_time_ms=avg_process_time_ms,
        success_rate=success_rate,
        top_keywords=top_keywords
    )

def create_search_log(db: Session, log_data: SearchLogCreateRequest) -> SearchLog:
    """
    创建搜索日志记录
    
    Args:
        db (Session): 数据库会话对象
        log_data (SearchLogCreateRequest): 搜索日志创建数据
        
    Returns:
        SearchLog: 创建成功的日志对象
    """
    new_log = SearchLog(**log_data.model_dump())
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return new_log

def delete_search_log(db: Session, log: SearchLog):
    """
    删除搜索日志记录
    
    Args:
        db (Session): 数据库会话对象
        log (SearchLog): 要删除的日志对象
    """
    db.delete(log)
    db.commit()