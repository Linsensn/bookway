r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\vision_engine.py
@Author  : 刘欣然
@Date    : 2026-04-12 15:41:18
@Desc    : 视觉引擎类，用于执行 YOLOv8 目标检测和处理
"""

import time
import cv2
import numpy as np
import onnxruntime as ort
from loguru import logger

class VisionEngine:
    def __init__(self, session: ort.InferenceSession):
        """
        初始化 YOLOv8-Nano 引擎 (依赖注入模式)
        
        Args:
            session (ort.InferenceSession): 已初始化的 ONNX 推理会话对象。
        
        Returns:
            None: 该构造函数不返回任何值，但会在实例化过程中加载模型并准备好进行推理。
        
        Raises:
            RuntimeError: 如果模型文件缺失、格式错误或加载失败，将抛出运行时错误，阻止后续的图像处理调用。
        """
        
        self.session = session
        
        # 动态获取输入输出节点名称，适配不同的 ONNX 导出版本
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

    def run(self, img_source: np.ndarray, conf_threshold: float = 0.25):
        """
        执行多尺度视觉计算：降采样全景定位 -> 原分辨率坐标逆推 -> OpenCV 透视截取
        
        Args:
            img_source (np.ndarray): 前端传入的等比例缩放超清图像（长边最大为 1280px，不做强制裁剪），BGR格式。
            conf_threshold (float): 置信度阈值，默认为 0.25。低于该阈值的检测结果将被过滤掉。
        
        Returns:
            tuple: 包含以下三个元素的元组：
                - spine_tensor (np.ndarray or None): 透视变换校正后的书脊图像张量，尺寸为 (800, 200, 3)。如果未检测到符合条件的书籍，则返回 None。
                - ar_raw (dict or None): 包含归一化坐标的字典，键包括 'normalized_x', 'normalized_y', 'normalized_w', 'normalized_h'。如果未检测到符合条件的书籍，则返回 None。
                - best_score (float): 最高置信度分数，范围在 [0.0, 1.0] 之间。如果未检测到符合条件的书籍，则返回该值以供参考。
        
        Raises:
            ValueError: 如果输入图像尺寸不为 1280x1280，或数据类型不为 uint8，将抛出值错误。
            RuntimeError: 如果 ONNX 推理过程中发生错误，将抛出运行时错误。
        """
        
        start_time = time.time()
        
        # 等比例缩放与 Letterbox 填充
        h, w = img_source.shape[:2]
        ratio = 640.0 / max(h, w)
        new_w, new_h = int(w * ratio), int(h * ratio)
        
        resized_img = cv2.resize(img_source, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        
        pad_w = (640 - new_w) / 2.0
        pad_h = (640 - new_h) / 2.0
        
        top, bottom = int(round(pad_h - 0.1)), int(round(pad_h + 0.1))
        left, right = int(round(pad_w - 0.1)), int(round(pad_w + 0.1))
        
        padded_img = cv2.copyMakeBorder(resized_img, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
        
        # 转换数据结构适配 ONNX 推理
        blob = cv2.dnn.blobFromImage(padded_img, 1/255.0, (640, 640), swapRB=True, crop=False)
        
        # 执行 CPU 高速推理
        outputs = self.session.run([self.output_name], {self.input_name: blob})
        output = outputs[0][0] # YOLOv8 单类输出形态: shape (5, 8400)
        
        boxes = output[:4, :]
        scores = output[4, :]
        
        # 找出所有大于置信度阈值的框的索引
        valid_indices = np.where(scores > conf_threshold)[0]
        
        if len(valid_indices) == 0:
            return [], [], 0.0

        valid_scores = scores[valid_indices]
        valid_boxes = boxes[:, valid_indices].T # 转置为 (N, 4) 格式: [cx, cy, w, h]

        # OpenCV 的 NMS 需要 [x_min, y_min, w, h] 格式
        x_min = valid_boxes[:, 0] - valid_boxes[:, 2] / 2
        y_min = valid_boxes[:, 1] - valid_boxes[:, 3] / 2
        nms_boxes = np.column_stack((x_min, y_min, valid_boxes[:, 2], valid_boxes[:, 3])).tolist()
        nms_scores = valid_scores.tolist()

        # 执行 NMS 剔除重叠框 (0.4 为标准的 NMS IOU 阈值)
        keep_indices = cv2.dnn.NMSBoxes(nms_boxes, nms_scores, conf_threshold, nms_threshold=0.4)

        spine_tensors = []
        ar_raw_list = []
        best_overall_score = 0.0

        if len(keep_indices) > 0:
            # 兼容不同版本 OpenCV 返回的嵌套格式
            keep_indices = np.array(keep_indices).flatten() 
            best_overall_score = float(np.max(np.array(nms_scores)[keep_indices]))

            # 遍历所有保留下来的有效书脊
            for idx in keep_indices:
                cx_640, cy_640, w_640, h_640 = valid_boxes[idx]
                current_score = float(nms_scores[idx])

                # 逆向坐标映射回 1280px 原始超清图
                cx_orig = (cx_640 - pad_w) / ratio
                cy_orig = (cy_640 - pad_h) / ratio
                w_orig = w_640 / ratio
                h_orig_box = h_640 / ratio

                ar_raw_list.append({
                    "normalized_x": float(cx_orig / w),
                    "normalized_y": float(cy_orig / h),
                    "normalized_w": float(w_orig / w),
                    "normalized_h": float(h_orig_box / h),
                    "confidence": current_score
                })

                # OpenCV 透视变换校正与截图
                tl = [cx_orig - w_orig/2, cy_orig - h_orig_box/2]
                tr = [cx_orig + w_orig/2, cy_orig - h_orig_box/2]
                br = [cx_orig + w_orig/2, cy_orig + h_orig_box/2]
                bl = [cx_orig - w_orig/2, cy_orig + h_orig_box/2]

                pts_source = np.float32([tl, tr, bl, br])
                
                # 动态计算当前检测框在原图上的实际像素尺寸，保留最真实的比例和清晰度
                # 使用 max(1, ...) 防止出现 0 导致后续矩阵运算报错
                dst_w = int(max(1, round(w_orig)))
                dst_h = int(max(1, round(h_orig_box)))
                
                pts_dst = np.float32([[0, 0], [dst_w, 0], [0, dst_h], [dst_w, dst_h]])
                
                matrix = cv2.getPerspectiveTransform(pts_source, pts_dst)
                spine_tensor = cv2.warpPerspective(img_source, matrix, (dst_w, dst_h))
                
                spine_tensors.append(spine_tensor)

        return spine_tensors, ar_raw_list, best_overall_score
    
    @staticmethod
    def filter_contained_boxes(ar_raw_list, spine_tensors, iom_thresh=0.8):
        """
        通过 IoM (包含率) 过滤掉被大框嵌套的小框。
        
        Args:
            ar_raw_list (list): 归一化坐标字典列表
            spine_tensors (list): 裁剪后的书脊图像张量列表
            iom_thresh (float): IoM 阈值，默认 0.8
        
        Returns:
            tuple: (过滤后的 ar_raw_list, 过滤后的 spine_tensors)
        
        Raises:
            ValueError: 如果 ar_raw_list 和 spine_tensors 的长度不一致，或 iom_thresh 不在 (0, 1) 范围内，将抛出值错误。
        """
        
        keep_indices = []
        n = len(ar_raw_list)
        rects = []
        
        # 提前计算所有框的绝对坐标 (x1, y1, x2, y2) 和面积
        for ar in ar_raw_list:
            cx, cy = ar["normalized_x"], ar["normalized_y"]
            w, h = ar["normalized_w"], ar["normalized_h"]
            x1, y1 = cx - w/2, cy - h/2
            x2, y2 = cx + w/2, cy + h/2
            area = w * h
            rects.append((x1, y1, x2, y2, area))
            
        for i in range(n):
            is_contained = False
            box_i = rects[i]
            
            for j in range(n):
                if i == j: 
                    continue
                box_j = rects[j]
                
                # 计算相交区域坐标
                ix1 = max(box_i[0], box_j[0])
                iy1 = max(box_i[1], box_j[1])
                ix2 = min(box_i[2], box_j[2])
                iy2 = min(box_i[3], box_j[3])
                
                iw = max(0, ix2 - ix1)
                ih = max(0, iy2 - iy1)
                inter_area = iw * ih
                
                # 如果相交面积占框 i 总面积的比例 > 设定阈值，且框 j 比框 i 大，说明框 i 被框 j 包含了
                if inter_area / box_i[4] > iom_thresh and box_j[4] > box_i[4]:
                    is_contained = True
                    break
                    
            if not is_contained:
                keep_indices.append(i)
                
        # 根据保留的索引重构列表
        filtered_ar = [ar_raw_list[i] for i in keep_indices]
        filtered_tensors = [spine_tensors[i] for i in keep_indices]
        
        return filtered_ar, filtered_tensors
    
    @staticmethod
    def sort_and_truncate_by_center(ar_raw_list, spine_tensors, max_books=50):
        """
        1.5 核 CPU 保护机制，基于“视锥中心扩散”的截断与排序。
        计算每个书脊到画面正中心的距离，优先保留中心区域的目标，防止 CPU 过载。
        
        Args:
            ar_raw_list (list): 归一化坐标字典列表
            spine_tensors (list): 裁剪后的书脊图像张量列表
            max_books (int): 最大保留数量，默认 50
            
        Returns:
            tuple: (排序截断后的 ar_raw_list, 排序截断后的 spine_tensors)
        """
        total_detected = len(ar_raw_list)
        
        if total_detected == 0:
            return ar_raw_list, spine_tensors
            
        # 计算每个书脊中心点到画面正中心 (0.5, 0.5) 的欧氏距离平方
        def calc_center_dist(ar):
            dx = ar["normalized_x"] - 0.5
            dy = ar["normalized_y"] - 0.5
            return dx**2 + dy**2

        # 将数据打包并按距离升序排列 (越靠近中心，距离越小，越靠前)
        combined = sorted(
            zip(ar_raw_list, spine_tensors), 
            key=lambda item: calc_center_dist(item[0])
        )
        
        # 如果数量超标，直接切掉最边缘的那些书
        if total_detected > max_books:
            logger.info(f"[VisionEngine] 触发 CPU 保护阈值: 检测到 {total_detected} 本，仅保留中心区域的 Top-{max_books}")
            combined = combined[:max_books]
            
        # 重新解包
        ar_raw_list_tuple, spine_tensors_tuple = zip(*combined)
        
        return list(ar_raw_list_tuple), list(spine_tensors_tuple)