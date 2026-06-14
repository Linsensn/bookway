r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\llm\recommend.py
@Author  : 刘欣然
@Date    : 2026-06-12 02:27:22
@Desc    : LLM 书籍推荐接口
"""

from fastapi import APIRouter, Form, Header, Request
from config.settings import settings 
from loguru import logger

from utils.response import success
from utils.exceptions import CustomAPIException, ErrorCode
from schemas.common import ResponseModel
from schemas.schema_llm import RecommendResponseData

router = APIRouter(tags=["AI书籍推荐"])

@router.post("/recommend", response_model=ResponseModel[RecommendResponseData], summary="生成书籍推荐语")
async def generate_book_recommendation(
    request: Request,
    book_title: str = Form(..., description="书籍名称"),
    author: str = Form("未知", description="作者"),
    x_device_id: str = Header(..., alias="X-Device-ID", description="C端设备唯一标识")
):
    logger.info(f"[LLM] 收到来自设备 {x_device_id} 的推荐请求: 《{book_title}》")

    # 未开启 LLM 功能时返回兜底文案
    if not settings.LLM_ENABLED:
        fallback_data = RecommendResponseData(
            book_title=book_title,
            recommendation="系统 AI 推荐功能暂时关闭，敬请期待！"
        )
        return success(data=fallback_data, message="LLM 服务未启用")

    try:
        # 从全局挂载点提取单例大模型引擎
        llm_engine = request.app.state.llm_engine
        recommendation = await llm_engine.generate_recommendation(book_title, author)
        
        res_data = RecommendResponseData(
            book_title=book_title,
            recommendation=recommendation
        )
        return success(data=res_data, message="推荐语生成成功")
        
    except Exception as e:
        logger.error(f"[LLM] 大模型调用发生异常: {e}")
        
        raise CustomAPIException(ErrorCode.LLM_RECOMMEND_BUSY)