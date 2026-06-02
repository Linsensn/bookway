r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\levenshtein.py
@Author  : 刘欣然
@Date    : 2026-05-31 22:25:34
@Desc    : 独立封装的 OCR 专用 Levenshtein 模糊匹配算法，支持形近字降权与动态容忍阈值。
"""


import numpy as np
from typing import List, Optional, Tuple

# 定义 OCR 常见形近字集合，用于在动态规划中降低替换代价
OCR_SIMILAR_GROUPS = [
    {'1', 'l', 'I', 'i', '7', '|'},
    {'0', 'O', 'o', 'Q', 'D'},
    {'8', 'B'},
    {'5', 'S', 's'},
    {'2', 'Z', 'z'},
    {'9', 'g', 'q', 'P'}
]

class OCRMatcher:
    """
    专门针对 OCR 识别结果设计的模糊匹配引擎。
    """
    
    @staticmethod
    def _get_substitution_cost(c1: str, c2: str) -> float:
        """
        计算两个单字符之间的替换代价。
        
        Args:
            c1 (str): 字符 1
            c2 (str): 字符 2
            
        Returns:
            float: 完全匹配返回 0.0；属于形近字返回 0.2；完全不匹配返回 1.0。
        """
        if c1 == c2:
            return 0.0
            
        # 忽略大小写对比形近字
        c1_lower, c2_lower = c1.lower(), c2.lower()
        if c1_lower == c2_lower:
            return 0.1 # 仅大小写不同的代价极低
            
        for group in OCR_SIMILAR_GROUPS:
            if c1 in group and c2 in group:
                return 0.2  # 命中形近字簇，大幅降低惩罚
                
        return 1.0

    @classmethod
    def calculate_distance(cls, source: str, target: str) -> float:
        """
        计算两个字符串之间的加权 Levenshtein 距离。
        
        Args:
            source (str): OCR 识别出的源文本。
            target (str): 数据库中的目标标准文本。
            
        Returns:
            float: 加权编辑距离。数值越小，相似度越高。
        """
        # 针对空字符串的防御性编程
        if not source:
            return len(target)
        if not target:
            return len(source)
            
        len_s, len_t = len(source), len(target)
        
        # 初始化 DP 矩阵
        dp = np.zeros((len_s + 1, len_t + 1), dtype=float)
        
        for i in range(len_s + 1):
            dp[i][0] = float(i)
        for j in range(len_t + 1):
            dp[0][j] = float(j)
            
        # 动态规划状态转移
        for i in range(1, len_s + 1):
            for j in range(1, len_t + 1):
                sub_cost = cls._get_substitution_cost(source[i - 1], target[j - 1])
                
                dp[i][j] = min(
                    dp[i - 1][j] + 1.0,           # 删除代价
                    dp[i][j - 1] + 1.0,           # 插入代价
                    dp[i - 1][j - 1] + sub_cost   # 替换代价 (动态权重)
                )
                
        return float(dp[len_s][len_t])

    @classmethod
    def find_best_match(
        cls, 
        ocr_text: str, 
        candidates: List[str], 
        threshold: float = 2.0
    ) -> Optional[Tuple[str, float]]:
        """
        在候选列表中寻找最佳对齐的文本。
        
        Args:
            ocr_text (str): 引擎输出的带瑕疵 OCR 文本。
            candidates (List[str]): 从 SQL 提取出的候选书名列表。
            threshold (float): 容忍阈值。距离大于此值的匹配将被丢弃。
        
        Returns:
            Optional[Tuple[str, float]]: 返回 (最佳匹配词, 距离分数)。未匹配到则返回 None。
        """
        if not ocr_text or not candidates:
            return None
            
        best_candidate = None
        min_distance = float('inf')
        
        for candidate in candidates:
            dist = cls.calculate_distance(ocr_text, candidate)
            if dist < min_distance:
                min_distance = dist
                best_candidate = candidate
                
        # 校验是否在容忍阈值范围内
        if min_distance <= threshold:
            return best_candidate, min_distance
            
        return None

# ==========================================
# 模块测试与调用示例 (可单独执行验证)
# ==========================================
if __name__ == "__main__":
    # 模拟从数据库获取的候选书名列表
    db_candidates = [
        "Python深度学习",
        "C++ Primer Plus",
        "1984",
        "流畅的Python",
        "深入理解计算机系统"
    ]
    
    # 模拟 PaddleOCR 返回的瑕疵数据 (形近字错误)
    test_cases = [
        ("Pyth0n深度学习", 1.5),  # '0' 和 'o' 混淆
        ("I984", 1.0),           # 'I' 和 '1' 混淆
        ("流畅的Pythen", 2.0),    # 普通错别字 'e' 和 'o' (替换代价为1)
        ("深入理解计算系统", 2.0) # 漏字错位 (删除代价为1)
    ]
    
    print(f"{'OCR 识别文本':<15} | {'匹配结果':<15} | {'编辑距离':<8} | {'状态'}")
    print("-" * 55)
    
    for ocr_str, max_thresh in test_cases:
        result = OCRMatcher.find_best_match(ocr_str, db_candidates, threshold=max_thresh)
        if result:
            matched_title, distance = result
            print(f"{ocr_str:<15} | {matched_title:<15} | {distance:<8.2f} | ✅ 成功接入")
        else:
            print(f"{ocr_str:<15} | {'无匹配':<15} | {'-':<8} | ❌ 超出阈值")