r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\ocr_engine.py
@Author  : 刘欣然
@Date    : 2026-06-07 16:25:46
@Desc    : 纯 ONNX 视觉字符识别 (OCR) 引擎类，用于执行 INT8 量化模型的文本推理
"""

import cv2
import numpy as np
import onnxruntime as ort
from loguru import logger

class OCREngine:
    def __init__(self, session: ort.InferenceSession, char_list: list):
        """
        初始化 ONNX OCR 引擎 (依赖注入模式)
        
        Args:
            session (ort.InferenceSession): 已初始化的 ONNX 推理会话对象 (通常为 INT8 量化版本)。
            char_list (list): OCR 字典列表，首位必须为 <blank>。
        """
        
        self.session = session
        self.char_list = char_list
        
        # 动态获取输入节点名称
        self.input_name = self.session.get_inputs()[0].name

    def run(self, spine_img: np.ndarray) -> tuple[str, float]:
        """
        执行单张书脊图像的文本识别推理。
        
        Args:
            spine_img (np.ndarray): 经过 YOLO 截取并可能经过透视变换的书脊图像张量 (BGR 格式)。
            
        Returns:
            tuple: 包含以下两个元素的元组：
                - title_text (str): 识别出的中文书名文本。
                - confidence (float): OCR 综合置信度 [0.0, 1.0]。识别失败时返回 "未知书名", 0.0。
        """
        try:
            # 旋转判定：如果是垂直书脊，使其逆时针旋转 90 度躺平
            h, w = spine_img.shape[:2]
            if h > w * 1.5:  
                process_img = cv2.rotate(spine_img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            else:
                process_img = spine_img

            # 图像尺寸计算与归一化预处理
            h, w = process_img.shape[:2]
            max_wh_ratio = w / float(h)
            input_tensor = self._resize_norm_img(process_img, max_wh_ratio)

            # 执行 ONNX 极速推理
            preds = self.session.run(None, {self.input_name: input_tensor})[0]
            
            # CTC 贪心解码
            title_text, ocr_conf = self._ctc_decode(preds)
            
            # 兜底空字符串
            if not title_text.strip():
                return "未知书名", 0.0
                
            return title_text, float(ocr_conf)

        except Exception as e:
            logger.error(f"[OCREngine] 推理发生异常: {e}")
            return "未知书名", 0.0

    @staticmethod
    def _resize_norm_img(img: np.ndarray, max_wh_ratio: float) -> np.ndarray:
        """
        图像缩放与 Standard Normalization 预处理，对齐 PaddleOCR 底层逻辑。
        
        Args:
            img (np.ndarray): 输入的书脊图像张量 (BGR 格式)。
            max_wh_ratio (float): 图像宽高比，用于动态调整输入宽度以适应不同书籍形态。
        
        Returns:
            np.ndarray: 预处理后的图像张量，形状为 (1, 3, 48, W)，其中 W 根据宽高比动态计算，且不超过 MAX_RATIO。
        
        Raises:
            ValueError: 如果输入图像尺寸不为 800x200，或数据类型不为 uint8，将抛出值错误。
        """
        
        img_c, img_h = 3, 48
        
        # 限制最大比例
        MAX_RATIO = 640 / 48.0 
        max_wh_ratio = min(max_wh_ratio, MAX_RATIO) 
        
        img_w = int(img_h * max_wh_ratio)
        h, w = img.shape[:2]
        ratio = w / float(h)
        
        # 计算缩放后的宽度，如果原图极其细长，宽度会被压缩以适应 MAX_RATIO
        resized_w = max(min(int(img_h * ratio), img_w), img_h)
        resized_img = cv2.resize(img, (resized_w, img_h))
        
        # 归一化 (-1 到 1 之间)
        resized_img = resized_img.astype('float32')
        resized_img = resized_img.transpose((2, 0, 1)) / 255.0
        resized_img -= 0.5
        resized_img /= 0.5
        
        # Padding 到固定长度矩阵
        padding_im = np.zeros((img_c, img_h, img_w), dtype=np.float32)
        padding_im[:, :, :resized_w] = resized_img
        
        return np.expand_dims(padding_im, axis=0)

    def _ctc_decode(self, preds: np.ndarray) -> tuple[str, float]:
        """
        CTC 解码逻辑，将概率张量翻译为明文汉字。
        
        Args:
            preds (np.ndarray): 模型输出的概率张量，形状为 (1, W, num_classes)，其中 W 是动态宽度。
        
        Returns:
            tuple[str, float]: 返回识别出的文本和对应的置信度。
        
        Raises:
            ValueError: 如果 preds 的形状不符合预期，或 char_list 为空，将抛出值错误。
        """

        preds_idx = preds.argmax(axis=2)[0]
        preds_prob = preds.max(axis=2)[0]
        
        text = ""
        conf_list = []
        
        for i in range(len(preds_idx)):
            idx = preds_idx[i]
            # 忽略 blank (通常为索引 0) 和相邻的重复字符
            if idx != 0 and not (i > 0 and preds_idx[i - 1] == idx):
                if idx < len(self.char_list):
                    text += self.char_list[idx]
                    conf_list.append(preds_prob[i])
                    
        conf = sum(conf_list) / len(conf_list) if conf_list else 0.0
        return text, conf