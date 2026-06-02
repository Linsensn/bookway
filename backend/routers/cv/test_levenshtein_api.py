r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\test_levenshtein_api.py
@Author  : 刘欣然
@Date    : 2026-05-31
@Desc    : 视觉算法单体测试路由：加权 Levenshtein 距离黑盒测试总线
"""

import time
import logging
from fastapi import APIRouter

# 引入基础统一响应契约
from schemas.common import ResponseModel
from utils.response import success

# 引入刚才封装好的核心算法引擎与测试契约
from utils.levenshtein import OCRMatcher
from schemas.schemas_test_levenshtein import LevenshteinTestRequest, LevenshteinTestResponseData, CandidateDistanceInfo

router = APIRouter(tags=["算法单体调试"])
logger = logging.getLogger(__name__)

@router.post(
    "/test/levenshtein", 
    summary="Levenshtein 模糊匹配算法单体测试", 
    response_model=ResponseModel[LevenshteinTestResponseData]
)
async def test_levenshtein_algorithm(payload: LevenshteinTestRequest):
    """
    此接口专为 Apifox 自动化测试/黑盒边界调优设计。
    
    通过将复杂的图文检索树解耦，本接口仅承接【任意带噪字符串】与【自定义文本候选池】，
    实时输出每个候选词的绝对编辑距离，用以验证形近字加权矩阵（如 0->o, I->1）的降权有效性。
    """
    start_time = time.time()
    
    ocr_text = payload.ocr_text
    candidates = payload.candidates
    threshold = payload.threshold
    
    logger.info(f"[AlgoTest] 触发 Levenshtein 独立测试. 目标串: '{ocr_text}', 候选池容量: {len(candidates)}")
    
    # 1. 遍历计算所有候选词的详细加权编辑距离
    all_results = []
    for candidate in candidates:
        dist = OCRMatcher.calculate_distance(ocr_text, candidate)
        all_results.append(
            CandidateDistanceInfo(
                candidate=candidate,
                distance=round(dist, 2) # 保留两位小数便于前端/Apifox清晰阅读
            )
        )
    
    # 2. 按照编辑距离由小到大（相似度由高到低）进行梯度排序
    all_results.sort(key=lambda x: x.distance)
    
    # 3. 调用核心检索函数获取匹配决策结果
    match_result = OCRMatcher.find_best_match(ocr_text, candidates, threshold=threshold)
    
    matched_title = None
    distance = None
    is_matched = False
    
    if match_result:
        matched_title, distance = match_result
        distance = round(distance, 2)
        is_matched = True
        logger.info(f"[AlgoTest] 算法决策成功命中: '{matched_title}' (距离: {distance})")
    else:
        logger.warning(f"[AlgoTest] 算法决策未命中任何词，均超出阈值 {threshold}")
        
    process_time_ms = int((time.time() - start_time) * 1000)
    
    # 4. 装载测试数据响应
    response_data = LevenshteinTestResponseData(
        matched_title=matched_title,
        distance=distance,
        is_matched=is_matched,
        all_results=all_results,
        process_time_ms=process_time_ms
    )
    
    return success(data=response_data)