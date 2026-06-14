r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\ws_recognize.py
@Author  : 刘欣然
@Date    : 2026-06-07 18:03:20
@Desc    : 视觉目标识别与定位 (WebSocket 双向极速版)
"""

import time
import cv2
import os
import re
import asyncio
import numpy as np
from loguru import logger
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from config.settings import settings

from utils.vision_engine import VisionEngine
from schemas.cv import BookInfo, SearchLevelEnum
from schemas.cv_websocket import WSSuccessEvent, WSEmptyEvent, WSErrorEvent

router = APIRouter(tags=["视觉算法-GPU双向"])

@router.websocket("/websocket/recognize")
async def websocket_recognize(websocket: WebSocket):
    # 接受 WebSocket 握手连接
    await websocket.accept()
    logger.info(f"[WebSocket] 客户端已连接: {websocket.client}")
    
    try:
        # 获取 YOLO ONNX Session 和 原生 PaddleOCR 引擎
        yolo_session = websocket.app.state.yolo_model
        paddle_ocr_engine = websocket.app.state.ocr_engine # (GPU原生版PaddleOCR自带字典，不需要额外传 char_list)
        
        # 实例化业务引擎
        vision_engine = VisionEngine(session=yolo_session)

        while True:
            # 接收前端传来的二进制图像流 (Blob)
            image_bytes = await websocket.receive_bytes()
            start_time = time.time()
            
            # 极速解码
            nparr = np.frombuffer(image_bytes, np.uint8)
            img_1280 = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if img_1280 is None:
                err_event = WSErrorEvent(code=400, msg="无效的图像帧")
                await websocket.send_json(jsonable_encoder(err_event))
                continue

            # Debug 目录初始化 (每帧独立文件夹)
            save_dir = ""
            if settings.DEBUG:
                req_timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(start_time))
                req_id = f"{req_timestamp}_{int((start_time * 1000) % 1000):03d}"
                save_dir = os.path.join(os.path.dirname(__file__), "booktest", f"ws_req_{req_id}")
                os.makedirs(save_dir, exist_ok=True)

            # YOLOv8 推理
            spine_tensors, ar_raw_list, _ = await asyncio.to_thread(
                vision_engine.run, img_1280, 0.25
            )
            
            if not spine_tensors:
                # 画面中没书，直接返回空事件，让前端清空 AR 渲染
                await websocket.send_json(jsonable_encoder(WSEmptyEvent()))
                continue

            # 过滤嵌套框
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
                    logger.warning(f"[WS Debug] YOLO 标注图保存失败: {e}")

            result_list = []
            
            # 遍历所有的书脊进行 OCR
            for idx, (ar_coord, spine_img) in enumerate(zip(ar_raw_list, spine_tensors)):
                
                def run_paddle_recognize(img):
                    # 长宽比过大时躺平
                    h, w = img.shape[:2]
                    if h > w * 1.5:  
                        img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
                    
                    # 原生纯识别推理 (关闭检测 det=False，关闭方向分类 cls=False)
                    res = paddle_ocr_engine.ocr(img, det=False, cls=False)
                    
                    # 结果解析 (PaddleOCR 在 det=False 时的标准返回格式处理)
                    if res and len(res) > 0 and res[0]:
                        item = res[0]
                        # 兼容 PaddleOCR 不同版本可能返回的一维或二维列表
                        if isinstance(item, list) and len(item) > 0:
                            item = item[0]
                        if isinstance(item, tuple) and len(item) >= 2:
                            text, conf = item[0], float(item[1])
                            if text.strip():
                                return text, conf
                    return "未知书名", 0.0
                
                # 扔进线程池执行 PaddleOCR 推理
                title_text, ocr_conf = await asyncio.to_thread(run_paddle_recognize, spine_img)

                yolo_conf = ar_coord.pop("confidence", 0.0)

                # Debug：保存单张 OCR 裁切图
                if settings.DEBUG and save_dir:
                    try:
                        safe_title = re.sub(r'[\\/*?:"<>|]', "_", title_text) or "未识别"
                        filename = f"ocr_{idx+1}_{safe_title}_{ocr_conf:.2f}.jpg"
                        cv2.imwrite(os.path.join(save_dir, filename), spine_img)
                    except Exception:
                        pass 

                result_list.append(
                    BookInfo(
                        title=title_text, 
                        author="待检索", 
                        cover_url="", 
                        recommendation="",
                        yolo_confidence=yolo_conf, 
                        ocr_confidence=ocr_conf,
                        search_level=SearchLevelEnum.PRIMARY, 
                        **ar_coord
                    )
                )

            process_time_ms = int((time.time() - start_time) * 1000)
            
            # 强类型打包，将该帧的处理结果实时推送回前端
            success_event = WSSuccessEvent(
                process_time_ms=process_time_ms,
                total=len(result_list),
                data=result_list
            )
            
            await websocket.send_json(jsonable_encoder(success_event))

    except WebSocketDisconnect:
        logger.info(f"[WebSocket] 客户端主动断开连接: {websocket.client}")
    except Exception as e:
        logger.error(f"[WebSocket] 运行时异常: {e}")
        try:
            err_event = WSErrorEvent(code=500, msg=f"服务端核心异常: {str(e)}")
            await websocket.send_json(jsonable_encoder(err_event))
            await websocket.close()
        except:
            pass