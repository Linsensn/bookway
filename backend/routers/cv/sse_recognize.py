"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\sse_recognize.py
@Author  : 刘欣然
@Date    : 2026-06-06 20:43:42
@Desc    : 视觉目标识别与定位主控路由（SSE流式版）。
"""

import time
import os
import cv2
import re
import json
import asyncio
import numpy as np
from loguru import logger
from fastapi import APIRouter, UploadFile, File, Header, Request, Form, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from config.settings import settings
from utils.vision_engine import VisionEngine
from utils.ocr_engine import OCREngine
from schemas.cv import BookInfo, SearchLevelEnum
from schemas.cv_sse import SSEBaseEvent, SSEYoloDoneEvent, SSEProcessingEvent, SSEEndEvent, SSEErrorEvent
from fastapi.encoders import jsonable_encoder
from utils.exceptions import CustomAPIException, ErrorCode
from utils.deps import get_db

router = APIRouter(tags=["视觉算法-流式"])

def sse_pack(event_obj: SSEBaseEvent) -> str:
    """
    自动识别强类型事件对象并转化为标准 SSE 传输块
    
    Args:
        event_obj (SSEBaseEvent): 任何继承自 SSEBaseEvent 的事件对象，包含特定的 status 字段和业务数据
    
    Returns:
        str: 格式化为 SSE 规范的字符串块，准备通过 StreamingResponse 发送给前端
    
    Raises:
        TypeError: 如果传入的对象不是 SSEBaseEvent 的子类，则抛出类型错误
    """
    
    # 如果传入的是 Pydantic 模型类，利用其内部方法转为纯字典（同时处理好枚举等对象的序列化）
    event_dict = jsonable_encoder(event_obj)
    
    payload = f"data: {json.dumps(event_dict, ensure_ascii=False)}\n\n"
    return payload

@router.post("/sse/recognize", summary="视觉目标识别-SSE流式")
async def recognize_book_sse(
    request: Request,
    x_device_id: str = Header(..., alias="X-Device-ID", description="设备唯一标识"),
    image: UploadFile = File(..., description="前端上传的图像流"),
    client_timestamp: int = Form(0, description="客户端时间戳"),
    db: Session = Depends(get_db)
):
    start_time = time.time()
    
    try:
        image_bytes = await image.read()
        nparr = np.frombuffer(image_bytes, np.uint8)
        img_1280 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception as e:
        logger.error(f"[SSE Recognize] 图像解码失败: {e}")
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    if img_1280 is None:
        raise CustomAPIException(ErrorCode.BUSINESS_PARAM_ERROR)

    if not hasattr(request.app.state, "yolo_model") or request.app.state.yolo_model is None:
        raise CustomAPIException(ErrorCode.YOLO_SERVER_BUSY)

    # 初始化 Debug 目录
    save_dir = ""
    req_id = ""
    if settings.DEBUG:
        req_timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(start_time))
        req_id = f"{req_timestamp}_{int((start_time * 1000) % 1000):03d}"
        save_dir = os.path.join(os.path.dirname(__file__), "booktest", f"sse_req_{req_id}")
        os.makedirs(save_dir, exist_ok=True)

    # 进入生成器，遇到错误只能 yield 回前端
    async def event_generator():
        try:
            yolo_session = request.app.state.yolo_model
            vision_engine = VisionEngine(session=yolo_session)
            
            # YOLO 推理放入线程池
            spine_tensors, ar_raw_list, _ = await asyncio.to_thread(
                vision_engine.run, img_1280, 0.25
            )
            
            if not spine_tensors:
                yield sse_pack(SSEEndEvent(msg="未检测到任何有效书脊"))
                return

            ar_raw_list, spine_tensors = await asyncio.to_thread(
                VisionEngine.filter_contained_boxes, ar_raw_list, spine_tensors, 0.75
            )

            # 调用视锥中心扩散截断机制
            ar_raw_list, spine_tensors = VisionEngine.sort_and_truncate_by_center(
                ar_raw_list, spine_tensors, max_books=50
            )

            # Debug：保存 YOLO 整体标注图 
            if settings.DEBUG and save_dir:
                try:
                    debug_img = img_1280.copy()
                    img_h, img_w = debug_img.shape[:2]
                    for idx, ar in enumerate(ar_raw_list):
                        cx, cy = int(ar["normalized_x"] * img_w), int(ar["normalized_y"] * img_h)
                        bw, bh = int(ar["normalized_w"] * img_w), int(ar["normalized_h"] * img_h)
                        cv2.rectangle(debug_img, (int(cx - bw / 2), int(cy - bh / 2)), 
                                      (int(cx + bw / 2), int(cy + bh / 2)), (0, 255, 0), 2)
                    cv2.imwrite(os.path.join(save_dir, "yolo_debug.jpg"), debug_img)
                except Exception as e:
                    logger.warning(f"[SSE Debug] YOLO 标注图保存失败: {e}")

            # 推送 YOLO 完成信号
            yield sse_pack(SSEYoloDoneEvent(
                total=len(ar_raw_list),
                msg=f"YOLO 定位完成，共 {len(ar_raw_list)} 本书"
            ))

            ocr_engine = OCREngine(session=request.app.state.ocr_session, char_list=request.app.state.ocr_char_list)

             # 逐个进行 OCR 解析
            for idx, (ar_coord, spine_img) in enumerate(zip(ar_raw_list, spine_tensors)):
                try:
                    h, w = spine_img.shape[:2]
                    
                    title_text, ocr_conf = await asyncio.to_thread(ocr_engine.run, spine_img)
                    
                    yolo_conf = ar_coord.pop("confidence", 0.0)

                    # Debug：保存单张 OCR 裁切图 
                    if settings.DEBUG and save_dir:
                        try:
                            safe_title = re.sub(r'[\\/*?:"<>|]', "_", title_text) or "未识别"
                            filename = f"ocr_{idx+1}_{safe_title}_{ocr_conf:.2f}.jpg"
                            cv2.imwrite(os.path.join(save_dir, filename), spine_img)
                        except Exception:
                            pass 

                    book_data = BookInfo(
                        title=title_text, 
                        author="待检索", 
                        cover_url="", 
                        recommendation="",
                        yolo_confidence=yolo_conf, 
                        ocr_confidence=ocr_conf,
                        search_level=SearchLevelEnum.PRIMARY, 
                        **ar_coord
                    ).dict()

                    yield sse_pack(SSEProcessingEvent(index=idx + 1, data=book_data))

                except Exception as e:
                    logger.error(f"[SSE] 识别第 {idx+1} 本书时发生非致命异常，已跳过: {e}")
                    # 使用 continue 继续下一本书的识别，绝不断开流
                    continue 
                finally:
                    # 无论成功失败，都释放一下事件循环
                    await asyncio.sleep(0.01)

            # 最终收尾信号
            process_time_ms = int((time.time() - start_time) * 1000)
            yield sse_pack(SSEEndEvent(
                process_time_ms=process_time_ms,
                total_processed=len(ar_raw_list)
            ))

        except Exception as e:
            logger.error(f"[SSE 内部异常] {e}")
            # 如果流中途断裂，用 SSE 格式告知前端报错
            yield sse_pack(SSEErrorEvent(msg=f"后端处理异常: {str(e)}"))

    return StreamingResponse(event_generator(), media_type="text/event-stream")