"""
MediaPipe 工具函数 - 共享的手部检测功能
"""
import cv2
import mediapipe as mp
import numpy as np
import base64
from typing import List, Optional, Dict, Any
from app.core.config import json_config


# 初始化MediaPipe Hands（全局单例，避免重复初始化）
_mp_hands = None
_hands = None


def get_mediapipe_hands():
    """获取MediaPipe Hands实例（单例模式）"""
    global _mp_hands, _hands
    
    if _hands is None:
        # 从配置文件读取MediaPipe参数，如果没有则使用默认值
        mediapipe_config = json_config.get("mediapipe", {})
        
        _mp_hands = mp.solutions.hands
        _hands = _mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=mediapipe_config.get("max_num_hands", 2),
            model_complexity=mediapipe_config.get("model_complexity", 1),
            min_detection_confidence=mediapipe_config.get("min_detection_confidence", 0.5),
            min_tracking_confidence=mediapipe_config.get("min_tracking_confidence", 0.5)
        )
    
    return _hands


def decode_image_from_base64(image_data: str) -> np.ndarray:
    """
    从base64字符串解码图像
    :param image_data: base64编码的图像数据（不含前缀）
    :return: OpenCV图像数组 (BGR格式)
    """
    try:
        image_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise ValueError("无法解码图像数据")
        
        return image
    except Exception as e:
        raise ValueError(f"图像解码失败: {str(e)}")


def detect_hands_from_image(image: np.ndarray) -> Dict[str, Any]:
    """
    从图像中检测手部关键点
    :param image: OpenCV图像数组 (BGR格式)
    :return: 检测结果字典，包含 multiHandLandmarks 和 multiHandedness
    """
    hands = get_mediapipe_hands()
    
    # 转换为RGB（MediaPipe要求RGB格式）
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    rgb_image.flags.writeable = False
    
    # 检测手部关键点
    results = hands.process(rgb_image)
    
    # 格式化返回结果
    response_data = {
        "multiHandLandmarks": [],
        "multiHandedness": []
    }
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # 转换为列表格式（21个关键点，每个包含x, y, z）
            # 注意：这里保留完整的x, y, z坐标，后续extract_landmarks_vector会提取42维向量（只取x, y）
            landmarks = []
            for landmark in hand_landmarks.landmark:
                landmarks.append({
                    "x": landmark.x,
                    "y": landmark.y,
                    "z": landmark.z  # 保留z坐标，虽然ASL模型不使用，但保留完整数据供其他用途
                })
            response_data["multiHandLandmarks"].append(landmarks)
    
    if results.multi_handedness:
        for hand in results.multi_handedness:
            response_data["multiHandedness"].append({
                "label": hand.classification[0].label,
                "score": hand.classification[0].score
            })
    
    return response_data


def extract_landmarks_vector(landmarks: List[Dict[str, float]]) -> Optional[List[float]]:
    """
    从关键点列表提取42维向量（兼容ASL预训练模型格式）
    注意：参考项目使用相对坐标（x - min(x_), y - min(y_)），需要保持一致
    :param landmarks: 21个关键点列表，每个点包含 x, y, z
    :return: 42维向量 [x0-min_x, y0-min_y, x1-min_x, y1-min_y, ..., x20-min_x, y20-min_y]（相对坐标）
    """
    if not landmarks or len(landmarks) != 21:
        return None
    
    # 先收集所有x和y坐标
    x_coords = [point["x"] for point in landmarks]
    y_coords = [point["y"] for point in landmarks]
    
    # 计算最小x和最小y（用于相对坐标转换）
    min_x = min(x_coords)
    min_y = min(y_coords)
    
    # 提取相对坐标向量（与参考项目保持一致）
    vector = []
    for point in landmarks:
        vector.append(point["x"] - min_x)  # 相对于最小x的偏移
        vector.append(point["y"] - min_y)  # 相对于最小y的偏移
        # 不包含z坐标，与ASL预训练模型保持一致（42维）
    
    return vector


def vector_to_landmarks(vector: List[float]) -> Optional[List[Dict[str, float]]]:
    """
    将42维向量转换回关键点列表格式（用于绘制）
    :param vector: 42维向量 [x0, y0, x1, y1, ..., x20, y20]
    :return: 21个关键点列表，每个点包含 x, y, z（z坐标设为0）
    """
    if not vector or len(vector) != 42:
        return None
    
    landmarks = []
    for i in range(21):
        idx = i * 2
        landmarks.append({
            "x": vector[idx],
            "y": vector[idx + 1],
            "z": 0.0  # z坐标设为0（2D绘制不需要深度信息）
        })
    
    return landmarks


def detect_and_extract_vector(image_data: str) -> Optional[List[float]]:
    """
    从base64图像中检测手部并提取42维向量
    :param image_data: base64编码的图像数据（不含前缀）
    :return: 42维向量，如果未检测到手部则返回None
    """
    try:
        image = decode_image_from_base64(image_data)
        results = detect_hands_from_image(image)
        
        if results["multiHandLandmarks"] and len(results["multiHandLandmarks"]) > 0:
            # 使用第一只手的关键点
            landmarks = results["multiHandLandmarks"][0]
            return extract_landmarks_vector(landmarks)
        
        return None
    except Exception as e:
        raise ValueError(f"检测失败: {str(e)}")

