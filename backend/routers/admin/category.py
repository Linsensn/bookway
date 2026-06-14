r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\admin\category.py
@Author  : 刘欣然
@Date    : 2026-05-05 20:05:36
@Desc    : 后台管理端书籍分类相关接口，包含分类的增删改查与批量操作。
"""

from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from typing import Optional

from crud import crud_category
from schemas.category import (
    CategoryCreate, CategoryUpdate, CategoryResponse, 
    CategoryBatchCreateRequest, CategoryBatchDeleteRequest
)
from schemas.common import ResponseModel, PageResult
from utils.response import success
from utils.exceptions import ErrorCode, CustomAPIException
from utils.deps import get_db, get_current_admin

router = APIRouter(tags=["分类管理"])

@router.get("/categories/list", 
            summary="获取分类列表", 
            response_model=ResponseModel[PageResult[CategoryResponse]],
            dependencies=[Depends(get_current_admin)])
async def get_categories(
    page: int = 1, 
    page_size: int = 20, 
    db: Session = Depends(get_db)
):
    """
    获取书籍分类列表，支持分页查询。
    
    Args:
        page (int): 页码，从1开始，默认值为1。
        page_size (int): 每页显示的分类数量，默认值为20，最大值可能受限。
        db (Session): 数据库会话对象，用于执行查询。
    
    Returns:
        ResponseModel[PageResult[CategoryResponse]]: 包含分页数据的响应模型，包括分类列表、总数、当前页和页大小。
    """
    
    total, categories = crud_category.get_categories(db, page, page_size)
    page_data = PageResult[CategoryResponse](
        list=[CategoryResponse.model_validate(c) for c in categories], 
        total=total, 
        page=page, 
        page_size=page_size
    )
    return success(data=page_data.model_dump())

@router.post("/categories", 
             summary="新增分类", 
             response_model=ResponseModel[CategoryResponse],
             dependencies=[Depends(get_current_admin)])
async def create_category(
    category_in: CategoryCreate, 
    db: Session = Depends(get_db)
):
    """
    创建新的书籍分类。
    
    Args:
        category_in (CategoryCreate): 分类创建请求数据，包含分类名称等信息。
        db (Session): 数据库会话对象，用于执行创建操作。
    
    Returns:
        ResponseModel[CategoryResponse]: 包含新创建分类数据的响应模型。
    """
    new_category = crud_category.create_category(db, category_in)
    return success(data=CategoryResponse.model_validate(new_category).model_dump(), message="添加成功")

@router.post("/categories/batch", 
             summary="批量新增分类", 
             response_model=ResponseModel,
             dependencies=[Depends(get_current_admin)])
async def batch_create_categories(
    batch_in: CategoryBatchCreateRequest, 
    db: Session = Depends(get_db)
):
    """
    批量创建多个书籍分类。
    
    Args:
        batch_in (CategoryBatchCreateRequest): 批量创建请求数据，包含分类名称列表。
        db (Session): 数据库会话对象，用于执行批量创建操作。
    
    Returns:
        ResponseModel: 包含成功创建数量的消息响应模型。
    """
    count = crud_category.batch_create_categories(db, batch_in.names)
    return success(message=f"成功新增 {count} 个分类")

@router.delete("/categories/batch", 
               summary="批量删除分类", 
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def batch_delete_categories(
    batch_in: CategoryBatchDeleteRequest = Body(...), 
    db: Session = Depends(get_db)
):
    """
    批量删除书籍分类，跳过已绑定书籍的分类以保护数据完整性。
    
    Args:
        batch_in (CategoryBatchDeleteRequest): 批量删除请求数据，包含要删除的分类ID列表。
        db (Session): 数据库会话对象，用于执行批量删除操作。
    
    Returns:
        ResponseModel: 包含删除成功数量和跳过数量的消息响应模型。
    """
    # 返回成功删除的数量和跳过(受保护)的数量
    deleted_count, skipped_count = crud_category.batch_delete_categories(db, batch_in.ids)
    msg = f"成功删除 {deleted_count} 个分类"
    if skipped_count > 0:
        msg += f"，跳过受保护(已绑定书籍)分类 {skipped_count} 个"
    return success(message=msg)

@router.put("/categories/{category_id}", 
            summary="修改分类", 
            response_model=ResponseModel[CategoryResponse],
            dependencies=[Depends(get_current_admin)])
async def update_category(
    category_id: int, 
    category_in: CategoryUpdate, 
    db: Session = Depends(get_db)
):
    """
    更新指定书籍分类的信息。
    
    Args:
        category_id (int): 要更新的分类ID，必须存在于数据库中。
        category_in (CategoryUpdate): 分类更新请求数据，包含要修改的字段。
        db (Session): 数据库会话对象，用于执行更新操作。
    
    Returns:
        ResponseModel[CategoryResponse]: 包含更新后分类数据的响应模型。
    
    Raises:
        CustomAPIException: 当分类不存在时抛出 (code=CATEGORY_NOT_FOUND)。
    """
    # 先查出原有分类
    category_obj = db.query(crud_category.Category).filter(crud_category.Category.id == category_id).first()
    if not category_obj:
        raise CustomAPIException(code=ErrorCode.CATEGORY_NOT_FOUND)
    
    updated_category = crud_category.update_category(db, category_obj, category_in)
    return success(data=CategoryResponse.model_validate(updated_category).model_dump(), message="修改成功")

@router.delete("/categories/{category_id}", 
               summary="删除单个分类", 
               response_model=ResponseModel,
               dependencies=[Depends(get_current_admin)])
async def delete_category(
    category_id: int, 
    db: Session = Depends(get_db)
):
    """
    删除指定的单个书籍分类。
    
    Args:
        category_id (int): 要删除的分类ID，必须存在于数据库中。
        db (Session): 数据库会话对象，用于执行删除操作。
    
    Returns:
        ResponseModel: 包含删除成功消息的响应模型。
    
    Raises:
        CustomAPIException: 当分类不存在时抛出 (code=CATEGORY_NOT_FOUND)。
    """
    category_obj = db.query(crud_category.Category).filter(crud_category.Category.id == category_id).first()
    if not category_obj:
        raise CustomAPIException(code=ErrorCode.CATEGORY_NOT_FOUND)
    
    crud_category.delete_category(db, category_obj)
    return success(message="删除成功")