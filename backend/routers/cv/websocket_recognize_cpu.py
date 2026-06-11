r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\routers\cv\ws_recognize_cpu.py
@Author  : 刘欣然
@Date    : 2026-06-10 10:25:28
@Desc    : 视觉目标识别与定位 (WebSocket 双向极速版 - CPU/ONNX 专供)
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
from utils.deps import get_db 
from utils.search_engine import SearchEngine 

from utils.vision_engine import VisionEngine
from utils.ocr_engine import OCREngine

from schemas.cv_websocket_cpu import (
    WSYoloDoneEvent, WSProcessingEvent, WSEndEvent, 
    WSErrorEvent, WSEmptyEvent, WSYoloBox, WSProcessingData
)

router = APIRouter(tags=["视觉算法-CPU双向"])

@router.websocket("/websocket/recognize/cpu")
async def websocket_recognize_cpu(websocket: WebSocket):
    # 接受 WebSocket 握手连接
    await websocket.accept()
    logger.info(f"[WebSocket-CPU] 客户端已连接: {websocket.client}")
    
    device_id = websocket.headers.get("X-Device-ID", "unknown_device")
    try:
        # 获取 YOLO ONNX Session
        yolo_session = websocket.app.state.yolo_model
        
        # 获取 ONNX 版本的 OCR Session 和 共有字典
        ocr_session = websocket.app.state.ocr_session
        ocr_char_list = websocket.app.state.ocr_char_list
        
        # 实例化业务引擎
        vision_engine = VisionEngine(session=yolo_session)
        ocr_engine = OCREngine(session=ocr_session, char_list=ocr_char_list)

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


            # Debug 目录初始化
            save_dir = ""
            if settings.DEBUG:
                req_timestamp = time.strftime("%Y%m%d_%H%M%S", time.localtime(start_time))
                req_id = f"{req_timestamp}_{int((start_time * 1000) % 1000):03d}"
                save_dir = os.path.join(os.path.dirname(__file__), "booktest", f"ws_cpu_req_{req_id}")
                os.makedirs(save_dir, exist_ok=True)

            # YOLOv8 推理 (放入线程池防阻塞)
            spine_tensors, ar_raw_list, _ = await asyncio.to_thread(
                vision_engine.run, img_1280, 0.25
            )
            
            if not spine_tensors:
                # 画面无书，下发 EMPTY 状态
                await websocket.send_json(jsonable_encoder(WSEmptyEvent()))
                continue

            # 过滤与截断机制
            ar_raw_list, spine_tensors = await asyncio.to_thread(
                VisionEngine.filter_contained_boxes, ar_raw_list, spine_tensors, 0.75
            )
            ar_raw_list, spine_tensors = VisionEngine.sort_and_truncate_by_center(
                ar_raw_list, spine_tensors, max_books=50
            )

            # YOLO_DONE 
            yolo_boxes = []
            for idx, ar in enumerate(ar_raw_list):
                book_id = f"bk_{int(start_time * 1000)}_{idx}"
                ar["book_id"] = book_id  # 注入 ID 供后续 OCR 使用
                
                yolo_boxes.append(WSYoloBox(
                    book_id=book_id,
                    yolo_confidence=ar.get("confidence", 0.0),
                    normalized_x=ar["normalized_x"],
                    normalized_y=ar["normalized_y"],
                    normalized_w=ar["normalized_w"],
                    normalized_h=ar["normalized_h"]
                ))
            
            yolo_event = WSYoloDoneEvent(
                total=len(yolo_boxes),
                msg=f"YOLO 定位完成，共 {len(yolo_boxes)} 本书",
                data=yolo_boxes
            )
            await websocket.send_json(jsonable_encoder(yolo_event))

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
                    logger.warning(f"[WS-CPU Debug] YOLO 标注图保存失败: {e}")

            # PROCESSING 
            # 每帧只开启一个数据库 Session，该帧内所有书复用此连接
            db_gen = get_db()
            db_session = next(db_gen)
            
            try:
                # 实例化三级检索引擎
                search_engine = SearchEngine(
                    db=db_session,
                    redis_client=websocket.app.state.redis,
                    app_state=websocket.app.state,
                    llm_engine=getattr(websocket.app.state, "llm_engine", None)
                )

                # 遍历每本书脊进行 OCR 与检索
                for idx, (ar_coord, spine_img) in enumerate(zip(ar_raw_list, spine_tensors)):
                    try:
                        title_text, ocr_conf = await asyncio.to_thread(ocr_engine.run, spine_img)

                        # Debug：保存单张 OCR 裁切图
                        if settings.DEBUG and save_dir:
                            try:
                                safe_title = re.sub(r'[\\/*?:"<>|]', "_", title_text) or "未识别"
                                filename = f"ocr_{idx+1}_{safe_title}_{ocr_conf:.2f}.jpg"
                                cv2.imwrite(os.path.join(save_dir, filename), spine_img)
                            except Exception as e:
                                logger.warning(f"[WS-CPU Debug] OCR 裁切图保存失败: {e}")

                        # 调用检索引擎 
                        search_result = await search_engine.triple_stage_search(
                            ocr_text=title_text,
                            device_id=device_id,
                            enable_llm=settings.LLM_ENABLED
                        )

                        # 将检索结果组装下发给前端
                        proc_data = WSProcessingData(
                            title=search_result.title,
                            author=search_result.author,
                            cover_url=search_result.cover_url,
                            recommendation=search_result.recommendation, 
                            ocr_confidence=ocr_conf,
                            search_level=search_result.search_level
                        )
                        
                        proc_event = WSProcessingEvent(
                            index=idx + 1,
                            book_id=ar_coord["book_id"],
                            data=proc_data
                        )
                        await websocket.send_json(jsonable_encoder(proc_event))

                    except Exception as e:
                        logger.error(f"[WebSocket-CPU] 识别第 {idx+1} 本书发生异常: {e}")
                        continue 
                    finally:
                        # 让出事件循环，防止阻塞心跳
                        await asyncio.sleep(0.001)

            finally:
                # 当前帧处理完毕后，确保释放数据库连接
                db_session.close()
                db_gen.close()

            # 状态流转 
            process_time_ms = int((time.time() - start_time) * 1000)
            end_event = WSEndEvent(
                process_time_ms=process_time_ms,
                total_processed=len(ar_raw_list),
                msg="本帧数据处理完毕"
            )
            await websocket.send_json(jsonable_encoder(end_event))

    except WebSocketDisconnect:
        logger.info(f"[WebSocket-CPU] 客户端主动断开连接: {websocket.client}")
    except Exception as e:
        logger.error(f"[WebSocket-CPU] 运行时异常: {e}")
        try:
            error_event = WSErrorEvent(
                code=500,
                msg=f"服务端核心异常: {str(e)}"
            )
            await websocket.send_json(jsonable_encoder(error_event))
            await websocket.close()
        except:
            logger.error(f"[WebSocket-CPU] 清理连接时发生异常: {e}")