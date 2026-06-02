r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\schemas\schemas_test_levenshtein.py
@Author  : 刘欣然
@Date    : 2026-05-31
@Desc    : Levenshtein 模糊匹配算法单体测试的数据契约定义
"""

from pydantic import BaseModel, Field
from typing import List, Optional

class LevenshteinTestRequest(BaseModel):
    """
    Levenshtein 测试接口请求体
    """
    ocr_text: str = Field(
        ..., 
        description="OCR 引擎识别出的带瑕疵、形近字错误的源文本", 
        example="Pyth0n深度学习"
    )
    candidates: List[str] = Field(
        ..., 
        description="来自数据库或检索池的标准图书名称候选列表", 
        example=["Python深度学习", "C++ Primer Plus", "流畅的Python", "深入理解计算机系统"]
    )
    threshold: float = Field(
        2.0, 
        description="编辑距离的最大容忍阈值，超过此分数的匹配将被过滤掉", 
        example=2.0
    )

class CandidateDistanceInfo(BaseModel):
    """
    单个候选词的距离计算细节（用于排查权重偏置）
    """
    candidate: str = Field(..., description="候选标准文本", example="Python深度学习")
    distance: float = Field(..., description="该候选词与 OCR 文本计算出的加权 Levenshtein 距离", example=0.2)

class LevenshteinTestResponseData(BaseModel):
    """
    Levenshtein 测试接口响应数据体
    """
    matched_title: Optional[str] = Field(None, description="最终胜出并成功对齐的标准书名（未命中则为 null）", example="Python深度学习")
    distance: Optional[float] = Field(None, description="最佳匹配词对应的编辑距离分数", example=0.2)
    is_matched: bool = Field(..., description="是否在设定的阈值内成功命中", example=True)
    all_results: List[CandidateDistanceInfo] = Field(..., description="全量候选词的距离明细，按距离从小到大排序，便于在 Apifox 中观察排序梯度")
    process_time_ms: int = Field(..., description="算法纯核心计算耗时（毫秒）", example=2)