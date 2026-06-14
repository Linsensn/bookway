r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\search_log.py
@Author  : 封旭清
@Date    : 2026-03-28 15:32:45
@Desc    : 搜索日志模型，记录用户每次书籍检索的行为与结果，用于数据分析与异常溯源。
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, JSON
from models.base import BaseModel

class SearchLog(BaseModel):
    """
    搜索日志表。

    记录每次书籍检索的完整链路快照。当一帧画面中包含多本书籍时，
    所有书籍的 YOLO 坐标、OCR 结果、AI 推荐等数据将以对象数组的形式保存在 JSON 字段中。

    Attributes:
        device_id (str): 设备唯一标识，用于并发限流与日志追踪
        search_keyword (str): 用户当时正在搜寻的目标书名
        snapshot (str): 带有识别框的当前摄像头画面截图的 Base64 数据 (Text)
        os_type (str): 操作系统(如 Android 12)
        browser_type (str): 浏览器环境(如 Chrome)
        
        is_success (bool): 后端是否成功完成本次识别任务（无服务端异常报错）
        target_found (bool): 画面中是否命中了用户正在寻找的目标书籍
        total_books (int): 画面中检测到的图书总数
        
        error_code (str): 失败时的错误码
        error_message (str): 失败时的错误信息
        process_time_ms (int): 后端总处理耗时(ms)
        
        recognized_books (list[dict]): 当前画面中识别出的所有书籍数组 (JSON)
    """

    __tablename__ = "search_logs"

    # 基础请求与设备信息 
    device_id = Column(String(64), nullable=False, index=True, comment="设备表的ID")
    search_keyword = Column(String(255), nullable=True, comment="搜索关键词(目标书名)")
    
    snapshot = Column(Text, nullable=True, comment="带有识别框的当前摄像头画面截图的 Base64 数据 (image/jpeg)")
    os_type = Column(String(50), nullable=True, comment="操作系统(如 Android 12)")
    browser_type = Column(String(50), nullable=True, comment="浏览器环境(如 Chrome)")
    
    # 总体执行结果与宏观统计 
    is_success = Column(Boolean, default=False, comment="是否成功完成本次任务")
    target_found = Column(Boolean, default=False, comment="是否命中了用户设定的目标搜寻书籍")
    total_books = Column(Integer, default=0, comment="检测到的图书总数")
    
    error_code = Column(String(20), nullable=True, comment="错误码")
    error_message = Column(Text, nullable=True, comment="错误信息")
    process_time_ms = Column(Integer, nullable=True, comment="处理耗时(ms)")

    # 详细识别数据集 
    recognized_books = Column(JSON, nullable=True, comment="""
        当前画面中识别出的所有书籍数组。
        [
            {
                "book_id": "uuid-string",
                "book_table_id": "1",
                "title": "三体",
                "author": "刘慈欣",
                "search_level": "PRIMARY",
                "title_similarity": 0.98,
                "is_target": true,
                "yolo_confidence": 0.92,
                "ocr_confidence": 0.89,
                "normalized_x": 0.51,
                "normalized_y": 0.45,
                "normalized_w": 0.20,
                "normalized_h": 0.40,
            }
        ]
    """)