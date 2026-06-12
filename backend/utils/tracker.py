r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\utils\tracker.py
@Author  : 刘欣然
@Date    : 2026-06-12 03:13:38
@Desc    : 基于 IoU 的简单目标跟踪器实现，用于在连续帧中为检测到的图书对象分配稳定的 track_id，支持基本的目标生命周期管理（新生、持续、丢失）。核心算法为贪婪匹配，适用于本项目中相对简单的场景，后续可根据需要升级为更复杂的多目标跟踪算法。
"""

import uuid
from typing import List, Dict

def calculate_iou(box1: List[float], box2: List[float]) -> float:
    """计算两个框的交并比 (IoU)，输入格式为 [cx, cy, w, h] 的归一化坐标"""
    x1_min, y1_min = box1[0] - box1[2]/2, box1[1] - box1[3]/2
    x1_max, y1_max = box1[0] + box1[2]/2, box1[1] + box1[3]/2
    x2_min, y2_min = box2[0] - box2[2]/2, box2[1] - box2[3]/2
    x2_max, y2_max = box2[0] + box2[2]/2, box2[1] + box2[3]/2

    inter_x_min = max(x1_min, x2_min)
    inter_y_min = max(y1_min, y2_min)
    inter_x_max = min(x1_max, x2_max)
    inter_y_max = min(y1_max, y2_max)

    inter_area = max(0, inter_x_max - inter_x_min) * max(0, inter_y_max - inter_y_min)
    if inter_area == 0:
        return 0.0

    box1_area = (x1_max - x1_min) * (y1_max - y1_min)
    box2_area = (x2_max - x2_min) * (y2_max - y2_min)
    
    return inter_area / float(box1_area + box2_area - inter_area)

class Track:
    def __init__(self, box: List[float]):
        self.track_id = uuid.uuid4().hex[:8] 
        self.box = box
        self.hits = 1 
        self.time_since_update = 0 

class IoUTracker:
    def __init__(self, max_age: int = 5, min_hits: int = 2, iou_threshold: float = 0.3):
        """
        max_age: 目标丢失多少帧后注销 (容忍度)
        min_hits: 连续出现多少帧才被确认为有效目标 (防止闪烁误检)
        iou_threshold: 匹配所需的最低交并比
        """
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.tracks: List[Track] = []

    def update(self, detections: List[Dict]) -> List[Dict]:
        """
        传入当前帧的检测字典列表，返回附带 track_id 的字典列表
        """
        if not detections:
            for trk in self.tracks:
                trk.time_since_update += 1
            self.tracks = [t for t in self.tracks if t.time_since_update <= self.max_age]
            return []

        det_boxes = [[d["normalized_x"], d["normalized_y"], d["normalized_w"], d["normalized_h"]] for d in detections]
        
        # 记录匹配状态
        matched_indices = [] # [(trk_idx, det_idx), ...]
        unmatched_dets = list(range(len(detections)))
        unmatched_trks = list(range(len(self.tracks)))

        # 贪婪匹配 IoU
        if self.tracks and det_boxes:
            iou_matrix = [[calculate_iou(trk.box, det) for det in det_boxes] for trk in self.tracks]
            candidates = sorted(
                (
                    (iou_matrix[t_idx][d_idx], t_idx, d_idx)
                    for t_idx in range(len(self.tracks))
                    for d_idx in range(len(det_boxes))
                    if iou_matrix[t_idx][d_idx] >= self.iou_threshold
                ),
                reverse=True
            )

            for _, t_idx, d_idx in candidates:
                if t_idx not in unmatched_trks or d_idx not in unmatched_dets:
                    continue
                matched_indices.append((t_idx, d_idx))
                unmatched_dets.remove(d_idx)
                unmatched_trks.remove(t_idx)

        # 更新已匹配的轨迹
        for t_idx, d_idx in matched_indices:
            self.tracks[t_idx].box = det_boxes[d_idx]
            self.tracks[t_idx].hits += 1
            self.tracks[t_idx].time_since_update = 0
            detections[d_idx]["track_id"] = self.tracks[t_idx].track_id

        # 处理未匹配的检测 (新生目标)
        for d_idx in unmatched_dets:
            new_trk = Track(det_boxes[d_idx])
            self.tracks.append(new_trk)
            detections[d_idx]["track_id"] = new_trk.track_id

        # 处理丢失的轨迹 (超时剔除)
        for t_idx in unmatched_trks:
            self.tracks[t_idx].time_since_update += 1
            
        self.tracks = [t for t in self.tracks if t.time_since_update <= self.max_age]

        # 仅返回满足 min_hits 连续帧条件的稳定目标
        active_detections = [
            det for det in detections 
            if "track_id" in det and any(t.track_id == det["track_id"] and t.hits >= self.min_hits for t in self.tracks)
        ]
        
        return active_detections
