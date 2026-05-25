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
import numpy as np
from fastapi import APIRouter, UploadFile, File, Header, Form, Depends, Request
from sqlalchemy.orm import Session

from schemas.cv import RecognizeResponseData, BookInfo, SearchLevelEnum
from schemas.common import ResponseModel
from utils.response import success
from utils.exceptions import CustomAPIException, ErrorCode
from utils.deps import get_db
from utils.vision_engine import VisionEngine

# TODO: 后续导入检索服务

router = APIRouter(tags=["视觉算法"])
logger = logging.getLogger(__name__)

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
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    if img_1280 is None:
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    # 从全局状态池中提取预加载模型
    if not hasattr(request.app.state, "yolo_model") or request.app.state.yolo_model is None:
        raise CustomAPIException(ErrorCode.YOLO_SERVER_BUSY)
    
    # 实例化轻量级引擎并执行推理
    yolo_session = request.app.state.yolo_model
    vision_engine = VisionEngine(session=yolo_session)
    
    spine_tensors, ar_raw_list, best_score = vision_engine.run(img_1280, conf_threshold=0.25)
    
    # 可视化 YOLO 识别结果，将框画在原图上并保存
    debug_img = img_1280.copy()  # 复制一份原图，以免污染后续流程
    img_h, img_w = debug_img.shape[:2]

    for idx, ar in enumerate(ar_raw_list):
        # 将归一化坐标 (0~1) 还原为实际像素坐标
        cx = int(ar["normalized_x"] * img_w)
        cy = int(ar["normalized_y"] * img_h)
        bw = int(ar["normalized_w"] * img_w)
        bh = int(ar["normalized_h"] * img_h)

        # 计算左上角和右下角坐标
        x1 = int(cx - bw / 2)
        y1 = int(cy - bh / 2)
        x2 = int(cx + bw / 2)
        y2 = int(cy + bh / 2)

        # 画矩形框 (颜色为 BGR: 绿色，线宽 2)
        cv2.rectangle(debug_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # 在框的上方写上序号和置信度 (颜色为 BGR: 红色)
        label = f"#{idx+1} ({ar['confidence']:.2f})"
        cv2.putText(debug_img, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    #  保存到本地磁盘以供调试验证，后续可删除或改为上传到日志平台
    save_dir = os.path.join(os.path.dirname(__file__), "booktest") # 保存在当前文件夹下的 booktest 子目录中
    os.makedirs(save_dir, exist_ok=True)
    debug_save_path = os.path.join(save_dir, "yolo_debug_output.jpg")
    is_success = cv2.imwrite(debug_save_path, debug_img)
    print(f"[Debug] 已将可视化图像保存至: {debug_save_path}")

    if not spine_tensors:
        raise CustomAPIException(code=ErrorCode.YOLO_CONF_TOO_LOW)

    # 从 FastAPI 的全局状态中获取预热好的 OCR 引擎
    ocr_engine = request.app.state.ocr_engine
    
    result_list = []
    
    # 将 YOLO 给出的坐标框和裁切好的书脊图一一对应遍历
    for idx, (ar_coord, spine_img) in enumerate(zip(ar_raw_list, spine_tensors)):
        
        # 核心：调用 ocr 引擎。det=False 告诉引擎直接识别整张图上的文字
        # ocr_res 的结构通常为: [[[('书名文本', 置信度)]]]
        ocr_res = ocr_engine.ocr(spine_img, det=False, cls=False)
        
        # 解析识别结果
        title_text = "未知书名"
        ocr_conf = 0.0
        
        if ocr_res and ocr_res[0]:
            title_text = ocr_res[0][0][0]  # 提取字符串
            ocr_conf = float(ocr_res[0][0][1]) # 提取置信度
            
        # TODO: 三级检索逻辑 (你可以在这里拿 title_text 去数据库模糊匹配)
        # book_entity = triple_stage_search(title_text, db)

        # 组装返回给前端的数据结构
        result_list.append(
            BookInfo(
                title=title_text, # 填入真实识别出的书脊文字
                author="待检索",
                cover_url="", 
                recommendation=f"OCR 原始置信度: {ocr_conf:.2f}",
                ar_render_coord=ar_coord,
                search_level=SearchLevelEnum.PRIMARY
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