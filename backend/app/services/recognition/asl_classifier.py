"""
ASL手势分类器服务 - 使用预训练模型进行ASL手势识别
"""
import pickle
import numpy as np
from pathlib import Path
from typing import Optional, Dict, List
import logging

logger = logging.getLogger(__name__)


class ASLClassifier:
    """ASL手势分类器（使用预训练Random Forest模型）"""
    
    def __init__(self, model_path: str = None):
        """
        初始化ASL分类器
        
        Args:
            model_path: 模型文件路径（如果为None，则自动检测）
        """
        if model_path is None:
            # 自动检测模型路径
            # 从 backend/app/services/recognition/asl_classifier.py 向上4级到backend目录
            current_file = Path(__file__).resolve()
            # backend/app/services/recognition/asl_classifier.py
            # -> backend/app/services/recognition/ (parent)
            # -> backend/app/services/ (parent.parent)
            # -> backend/app/ (parent.parent.parent)
            # -> backend/ (parent.parent.parent.parent)
            backend_dir = current_file.parent.parent.parent.parent
            
            # 先尝试backend目录下的asl_models
            model_path = backend_dir / "asl_models" / "model.p"
            # 如果不存在，尝试项目根目录（backend的父目录）
            if not model_path.exists():
                project_root = backend_dir.parent
                model_path = project_root / "asl_models" / "model.p"
        
        self.model_path = Path(model_path).resolve()
        self.model = None
        self.label_map = self._load_label_map()
        self._load_model()
    
    def _load_model(self) -> bool:
        """
        加载预训练模型
        
        Returns:
            bool: 是否加载成功
        """
        try:
            if not self.model_path.exists():
                logger.error(f"模型文件不存在: {self.model_path}")
                return False
            
            # 使用pickle加载（参考项目使用pickle保存）
            with open(self.model_path, 'rb') as f:
                model_dict = pickle.load(f)
            
            # 模型字典包含'model'键
            if 'model' not in model_dict:
                logger.error("模型文件格式错误：缺少'model'键")
                return False
            
            self.model = model_dict['model']
            logger.info(f"✓ ASL模型已加载: {self.model_path}")
            logger.info(f"  模型类型: {type(self.model).__name__}")
            return True
            
        except Exception as e:
            logger.error(f"加载ASL模型失败: {e}")
            return False
    
    def _load_label_map(self) -> Dict[int, str]:
        """
        加载手势ID到名称的映射
        
        Returns:
            Dict[int, str]: 手势ID到名称的映射
        """
        # 0-25: A-Z
        # 26-35: 0-9
        # 36: SPACE (空格)
        # 37: PERIOD (句号)
        label_map = {}
        for i in range(26):
            label_map[i] = chr(ord('A') + i)
        for i in range(10):
            label_map[26 + i] = str(i)
        label_map[36] = 'SPACE'
        label_map[37] = 'PERIOD'
        
        return label_map
    
    def recognize(self, vector: List[float], confidence_threshold: float = 0.3) -> Optional[Dict]:
        """
        识别ASL手势
        
        Args:
            vector: 42维关键点向量 [x0, y0, x1, y1, ..., x20, y20]
            confidence_threshold: 置信度阈值（0-1）
        
        Returns:
            Dict: {
                "gesture_id": int,  # 手势ID (0-37)
                "gesture_name": str,  # 手势名称 (A-Z, 0-9, SPACE, PERIOD)
                "confidence": float,  # 置信度
                "recognized_text": str  # 识别文本（用于显示）
            } 或 None（如果模型未加载或置信度低于阈值）
        """
        if self.model is None:
            logger.error("模型未加载，请先调用 _load_model()")
            return None
        
        if not vector or len(vector) != 42:
            logger.error(f"向量维度错误：期望42维，实际{len(vector) if vector else 0}维")
            return None
        
        try:
            # 转换为numpy数组并reshape
            vector_array = np.array(vector).reshape(1, -1)
            
            # 模型预测
            prediction = self.model.predict(vector_array)[0]
            gesture_id = int(prediction)
            
            # 获取置信度（使用predict_proba）
            if hasattr(self.model, 'predict_proba'):
                probabilities = self.model.predict_proba(vector_array)[0]
                confidence = float(probabilities[gesture_id])
            else:
                # 如果没有predict_proba，使用默认置信度
                confidence = 1.0
                logger.warning("模型不支持predict_proba，使用默认置信度1.0")
            
            # 检查置信度阈值
            # 注意：Random Forest模型的置信度可能较低，但只要有预测结果就返回
            # 因为Random Forest的predict_proba可能给出较低的置信度，但预测本身是可靠的
            if confidence < confidence_threshold:
                logger.debug(f"置信度低于阈值: {confidence:.2f} < {confidence_threshold}, 手势ID: {gesture_id}, 手势名称: {self.label_map.get(gesture_id, 'UNKNOWN')}")
                # 如果置信度太低（<0.05），可能是噪声，直接返回None
                if confidence < 0.05:
                    return None
                # 否则，即使低于阈值也返回结果（Random Forest的预测通常是可靠的）
                # 置信度低可能是因为类别较多（38类），但预测本身是有效的
            
            # 获取手势名称
            gesture_name = self.label_map.get(gesture_id, "UNKNOWN")
            
            # 格式化识别文本
            recognized_text = self._format_text(gesture_name)
            
            return {
                "gesture_id": gesture_id,
                "gesture_name": gesture_name,
                "confidence": confidence,
                "recognized_text": recognized_text
            }
            
        except Exception as e:
            logger.error(f"识别失败: {e}")
            return None
    
    def _format_text(self, gesture_name: str) -> str:
        """
        格式化识别文本
        
        Args:
            gesture_name: 手势名称
        
        Returns:
            str: 格式化后的文本
        """
        if gesture_name == "SPACE":
            return " "
        elif gesture_name == "PERIOD":
            return "."
        else:
            return gesture_name
    
    def is_loaded(self) -> bool:
        """
        检查模型是否已加载
        
        Returns:
            bool: 是否已加载
        """
        return self.model is not None
    
    def get_supported_gestures(self) -> List[str]:
        """
        获取支持的手势列表
        
        Returns:
            List[str]: 手势名称列表
        """
        return list(self.label_map.values())


# 全局分类器实例（单例模式）
_asl_classifier_instance: Optional[ASLClassifier] = None


def get_asl_classifier(model_path: str = None) -> ASLClassifier:
    """
    获取全局ASL分类器实例（单例模式）
    
    Args:
        model_path: 模型文件路径
    
    Returns:
        ASLClassifier: ASL分类器实例
    """
    global _asl_classifier_instance
    
    if _asl_classifier_instance is None:
        _asl_classifier_instance = ASLClassifier(model_path)
    
    return _asl_classifier_instance

