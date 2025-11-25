"""
手势分类器服务 - 使用SVM/KNN模型进行手势识别
"""
import numpy as np
import joblib
from pathlib import Path
from typing import Optional, Tuple, List, Dict
import json
import logging

logger = logging.getLogger(__name__)


class GestureClassifier:
    """手势分类器（SVM/KNN模型）"""
    
    def __init__(self, model_dir: str = "models"):
        """
        初始化手势分类器
        
        Args:
            model_dir: 模型文件目录
        """
        self.model_dir = Path(model_dir)
        self.model = None
        self.scaler = None
        self.label_map = {}  # 标签ID -> 手势名称
        self.label_map_reverse = {}  # 手势名称 -> 标签ID
        
    def load_model(self) -> bool:
        """
        加载训练好的模型
        
        Returns:
            bool: 是否加载成功
        """
        try:
            model_path = self.model_dir / "sign_recognition_model.pkl"
            scaler_path = self.model_dir / "scaler.pkl"
            label_map_path = self.model_dir / "label_map.json"
            
            if not model_path.exists():
                logger.warning(f"模型文件不存在: {model_path}")
                return False
            
            # 加载模型
            self.model = joblib.load(model_path)
            logger.info(f"✓ 模型已加载: {model_path}")
            
            # 加载scaler
            if scaler_path.exists():
                self.scaler = joblib.load(scaler_path)
                logger.info(f"✓ Scaler已加载: {scaler_path}")
            else:
                logger.warning(f"Scaler文件不存在: {scaler_path}")
                return False
            
            # 加载标签映射
            if label_map_path.exists():
                with open(label_map_path, "r", encoding="utf-8") as f:
                    self.label_map = json.load(f)
                # 生成反向映射
                self.label_map_reverse = {v: k for k, v in self.label_map.items()}
                logger.info(f"✓ 标签映射已加载: {label_map_path}")
                logger.info(f"  支持的手势: {list(self.label_map.keys())}")
            else:
                logger.warning(f"标签映射文件不存在: {label_map_path}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"加载模型失败: {e}")
            return False
    
    def predict(self, vector: List[float], confidence_threshold: float = 0.7) -> Optional[Dict]:
        """
        预测单个手势
        
        Args:
            vector: 63维关键点向量
            confidence_threshold: 置信度阈值
            
        Returns:
            Dict: {
                "gesture_name": str,  # 手势名称
                "gesture_id": int,    # 手势ID
                "confidence": float    # 置信度
            } 或 None（如果置信度低于阈值）
        """
        if self.model is None or self.scaler is None:
            logger.error("模型未加载，请先调用 load_model()")
            return None
        
        if len(vector) != 63:
            logger.error(f"向量维度错误: 期望63维，实际{len(vector)}维")
            return None
        
        try:
            # 标准化
            vector_array = np.array([vector])
            vector_scaled = self.scaler.transform(vector_array)
            
            # 预测
            prediction = self.model.predict(vector_scaled)[0]
            probabilities = self.model.predict_proba(vector_scaled)[0]
            confidence = probabilities[prediction]
            
            # 检查置信度
            if confidence < confidence_threshold:
                logger.debug(f"置信度低于阈值: {confidence:.2f} < {confidence_threshold}")
                return None
            
            # 获取手势名称
            gesture_id = int(prediction)
            gesture_name = self.label_map_reverse.get(gesture_id, f"未知手势_{gesture_id}")
            
            return {
                "gesture_name": gesture_name,
                "gesture_id": gesture_id,
                "confidence": float(confidence)
            }
            
        except Exception as e:
            logger.error(f"预测失败: {e}")
            return None
    
    def predict_batch(self, vectors: List[List[float]], confidence_threshold: float = 0.7) -> List[Dict]:
        """
        批量预测手势序列
        
        Args:
            vectors: 63维关键点向量列表
            confidence_threshold: 置信度阈值
            
        Returns:
            List[Dict]: 预测结果列表
        """
        results = []
        for vector in vectors:
            result = self.predict(vector, confidence_threshold)
            if result:
                results.append(result)
            else:
                results.append({
                    "gesture_name": "[未知手势]",
                    "gesture_id": -1,
                    "confidence": 0.0
                })
        return results
    
    def get_supported_gestures(self) -> List[str]:
        """
        获取支持的手势列表
        
        Returns:
            List[str]: 手势名称列表
        """
        return list(self.label_map.keys())
    
    def is_loaded(self) -> bool:
        """
        检查模型是否已加载
        
        Returns:
            bool: 是否已加载
        """
        return self.model is not None and self.scaler is not None


# 全局分类器实例（单例模式）
_classifier_instance: Optional[GestureClassifier] = None


def get_classifier(model_dir: str = "models") -> GestureClassifier:
    """
    获取全局分类器实例（单例模式）
    
    Args:
        model_dir: 模型文件目录
        
    Returns:
        GestureClassifier: 分类器实例
    """
    global _classifier_instance
    
    if _classifier_instance is None:
        _classifier_instance = GestureClassifier(model_dir)
        _classifier_instance.load_model()
    
    return _classifier_instance

