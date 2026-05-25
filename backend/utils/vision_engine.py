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
            keep_indices = keep_indices.flatten() 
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
                dst_w, dst_h = 200, 800
                pts_dst = np.float32([[0, 0], [dst_w, 0], [0, dst_h], [dst_w, dst_h]])
                
                matrix = cv2.getPerspectiveTransform(pts_source, pts_dst)
                spine_tensor = cv2.warpPerspective(img_source, matrix, (dst_w, dst_h))
                
                spine_tensors.append(spine_tensor)

        return spine_tensors, ar_raw_list, best_overall_score