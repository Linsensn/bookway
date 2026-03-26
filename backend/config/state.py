r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\config\state.py
@Author  : 刘欣然
@Date    : 2026-03-21 20:24:05
@Desc    : 全局状态变量定义模块，集中管理 AI 模型加载状态，供整个 FastAPI 应用访问与监控。
"""

# 全局状态变量，记录各 AI 模型的加载情况
MODEL_STATUS = {
    "yolo": False,
    "ocr": False,
    "llm": False
}