r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\recognize.py
@Author  : 刘欣然
@Date    : 2026-04-12 15:49:16
@Desc    : 视觉目标识别与定位主控路由。
"""

import logging
import time
import os
import cv2
import re
import numpy as np
from fastapi import APIRouter, UploadFile, File, Header, Form, Depends, Request
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from schemas.cv import RecognizeResponseData, BookInfo, SearchLevelEnum
from schemas.common import ResponseModel
from utils.response import success
from utils.exceptions import CustomAPIException, ErrorCode
from utils.deps import get_db
from utils.vision_engine import VisionEngine
from utils.levenshtein import OCRMatcher
# TODO: 后续导入检索服务

router = APIRouter(tags=["视觉算法"])
logger = logging.getLogger(__name__)

# 如果 .env 中没有配置，默认当作 False (生产环境)
IS_DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "t", "yes")
    
@router.post("/recognize", summary="视觉目标识别与定位", response_model=ResponseModel[RecognizeResponseData])
async def recognize_book(
    request: Request,
    x_device_id: str = Header(..., alias="X-Device-ID", description="设备ID"),
    image: UploadFile = File(..., description="1280px 图像流"),
    client_timestamp: int = Form(0, description="客户端时间戳"),
    db: Session = Depends(get_db)
):
    """
    此接口承接前端经过 Laplace 过滤后的图像 Blob 流，在后端依次流经 YOLOv8 裁切、OCR 提取与三级检索树，最终向客户端返回结构化的图书数据与 3D 渲染坐标。

    Args:
        x_device_id (str): 从请求头中提取的 C 端设备唯一标识，用于后续日志关联和数据分析。
        image (UploadFile): 前端上传的图像文件，要求经过 Laplace 过滤处理以突出边缘特征，适用于后续的 YOLOv8 定位算法。
        client_timestamp (int): 从表单数据中提取的客户端发起请求的时间戳（毫秒），用于后端性能监控和时序分析。

    Returns:
        ResponseModel[RecognizeResponseData]: 包含识别结果列表、处理时间和总书籍数量的标准 API 响应模型。

    Raises:
        CustomAPIException: 根据后端处理过程中可能出现的各种异常情况，抛出自定义 API 异常，包含特定的错误代码和消息，供前端进行针对性的错误处理和用户提示。
    """

    start_time = time.time()
    
    # 拦截并预处理图像流
    try:
        image_bytes = await image.read()
        nparr = np.frombuffer(image_bytes, np.uint8)
        img_1280 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception as e:
        logger.error(f"[Recognize] 图像解码失败: {e}")
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    if img_1280 is None:
        logger.error("[Recognize] 无法解码图像，可能格式不正确")
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    # 从全局状态池中提取预加载模型
    if not hasattr(request.app.state, "yolo_model") or request.app.state.yolo_model is None:
        logger.error("[Recognize] YOLO 模型未加载")
        raise CustomAPIException(ErrorCode.YOLO_SERVER_BUSY)
    
    # 实例化轻量级引擎并执行推理
    yolo_session = request.app.state.yolo_model
    vision_engine = VisionEngine(session=yolo_session)
    spine_tensors, ar_raw_list, best_score = vision_engine.run(img_1280, conf_threshold=0.25)
    
    if not spine_tensors:
        raise CustomAPIException(code=ErrorCode.YOLO_CONF_TOO_LOW)
    
    # 调用过滤算法清洗嵌套框 
    ar_raw_list, spine_tensors = VisionEngine.filter_contained_boxes(
        ar_raw_list, 
        spine_tensors, 
        iom_thresh=0.75
    )

    # 按 YOLO 置信度截断 Top-K
    MAX_BOOKS = 50  # 设定每次最多送入 OCR 识别的核心书籍数量 (5-10本)
    
    total_detected = len(ar_raw_list)
    if total_detected > MAX_BOOKS:
        # 将字典列表和图像张量打包，按 confidence 降序排序
        combined = sorted(
            zip(ar_raw_list, spine_tensors), 
            key=lambda item: item[0].get("confidence", 0.0), 
            reverse=True
        )
        
        # 截取前 MAX_BOOKS 个最高置信度的结果
        combined_top_k = combined[:MAX_BOOKS]
        
        # 重新解包覆盖原变量
        ar_raw_list_tuple, spine_tensors_tuple = zip(*combined_top_k)
        ar_raw_list = list(ar_raw_list_tuple)
        spine_tensors = list(spine_tensors_tuple)
        
        logger.info(f"[Recognize] 触发置信度截断: 检测到 {total_detected} 本，仅保留 Top-{MAX_BOOKS} 送入 OCR")
    
    # IS_DEBUG：YOLO 整体标注与目录初始化
    save_dir = ""
    if IS_DEBUG:
        req_timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(start_time))
        req_id = f"{req_timestamp}_{int((start_time * 1000) % 1000):03d}"
        save_dir = os.path.join(os.path.dirname(__file__), "booktest", f"req_{req_id}")
        os.makedirs(save_dir, exist_ok=True)
        
        debug_img = img_1280.copy()
        img_h, img_w = debug_img.shape[:2]

        for idx, ar in enumerate(ar_raw_list):
            cx = int(ar["normalized_x"] * img_w)
            cy = int(ar["normalized_y"] * img_h)
            bw = int(ar["normalized_w"] * img_w)
            bh = int(ar["normalized_h"] * img_h)

            x1 = int(cx - bw / 2)
            y1 = int(cy - bh / 2)
            x2 = int(cx + bw / 2)
            y2 = int(cy + bh / 2)

            cv2.rectangle(debug_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
            label = f"#{idx+1} ({ar['confidence']:.2f})"
            cv2.putText(debug_img, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        debug_save_path = os.path.join(save_dir, "yolo_debug_output.jpg")
        cv2.imwrite(debug_save_path, debug_img)
        logger.info(f"[Debug] 已开启调试模式，请求目录: {save_dir}")

    # 从 FastAPI 的全局状态中获取预热好的 OCR 引擎
    ocr_engine = request.app.state.ocr_engine
    result_list = []
    
    for idx, (ar_coord, spine_img) in enumerate(zip(ar_raw_list, spine_tensors)):
        
        # 针对每一张单独裁切出来的书脊小图进行长宽比判断
        h, w = spine_img.shape[:2]
        if h > w * 1.5:  
            # 如果是垂直书脊，使其逆时针旋转 90 度躺平
            process_img = cv2.rotate(spine_img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        else:
            process_img = spine_img

        # 把旋转后的 process_img 传给 OCR 引擎
        ocr_res = ocr_engine.ocr(process_img, det=False, cls=False)
        
        title_text = "未知书名"
        ocr_conf = 0.0
        
        if ocr_res and ocr_res[0]:
            title_text = ocr_res[0][0][0]
            ocr_conf = float(ocr_res[0][0][1])

        # 保存带有文字标注的单张书脊
        if IS_DEBUG and save_dir:
            try:
                # 过滤可能导致文件系统报错的非法字符
                safe_title = re.sub(r'[\\/*?:"<>|]', "_", title_text)
                if not safe_title.strip():
                    safe_title = "未识别"
                
                # 直接保存原始小图，文件名包含 index, 书名和置信度
                crop_filename = f"ocr_{idx+1}_{safe_title}_{ocr_conf:.2f}.jpg"
                cv2.imwrite(os.path.join(save_dir, crop_filename), spine_img)
                
            except Exception as e:
                logger.error(f"[Debug] 保存 OCR 裁切图片异常: {e}")

        # TODO: 三级检索逻辑 
        # book_entity = triple_stage_search(title_text, db)

        # 从字典中取出 YOLO 置信度并移除原键，防止 **ar_coord 解包时冲突
        yolo_conf = ar_coord.pop("confidence", 0.0)

        # 组装结果结构
        result_list.append(
            BookInfo(
                title=title_text,
                author="待检索",
                cover_url="", 
                recommendation="", # 清空该字段，留给未来真正的业务推荐语
                yolo_confidence=yolo_conf, # 明确传入 YOLO 分数
                ocr_confidence=ocr_conf,   # 明确传入 OCR 分数
                search_level=SearchLevelEnum.PRIMARY,
                **ar_coord  # 剩下的只有坐标 x, y, w, h
            )
        )


    # 组装最终结果数据并响应前端
    process_time_ms = int((time.time() - start_time) * 1000)

    data = RecognizeResponseData(
        result=result_list, 
        process_time_ms=process_time_ms,
        total_books=len(result_list)
    )
    
    return success(data=data)