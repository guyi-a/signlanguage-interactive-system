"""
文本生成服务 - 将手势序列转换为自然语言文本
"""
from typing import List, Dict, Optional


class TextGenerator:
    """文本生成器（手势序列 → 文本）"""
    
    def __init__(self):
        """初始化文本生成器"""
        # 手势名称到中文文本的映射（与recognize接口保持一致）
        self.gesture_to_text = {
            "hello": "你好",
            "thank_you": "谢谢",
            "goodbye": "再见",
            "i": "我",
            "want": "要",
            "love": "爱",
            "you": "你",
            "please": "请",
            "sorry": "对不起",
            "yes": "是",
            "no": "不",
            # 可以继续扩展
        }
    
    def generate_text(self, classified_gestures: List[Dict]) -> str:
        """
        将手势序列转换为文本
        
        Args:
            classified_gestures: 分类后的手势列表，每个元素包含：
                {
                    "gesture_name": str,  # 手势名称（如：hello, thank_you）
                    "confidence": float    # 置信度
                }
        
        Returns:
            str: 生成的文本（中文）
        """
        # 过滤未知手势
        valid_gestures = [
            g 
            for g in classified_gestures 
            if g["gesture_name"] != "[未知手势]"
        ]
        
        if not valid_gestures:
            return ""
        
        # 将手势名称转换为中文文本
        text_parts = []
        for gesture in valid_gestures:
            gesture_name = gesture["gesture_name"]
            # 如果映射中存在，使用中文；否则使用原名称
            chinese_text = self.gesture_to_text.get(gesture_name, gesture_name)
            text_parts.append(chinese_text)
        
        # 简单拼接（后续可以改进为语法规则组合）
        text = "".join(text_parts)
        
        return text
    
    def generate_text_with_grammar(self, classified_gestures: List[Dict]) -> str:
        """
        使用语法规则生成文本（更自然的表达）
        
        TODO: 实现语法规则组合
        - 主语+谓语+宾语
        - 修饰词+名词
        - 等等
        
        Args:
            classified_gestures: 分类后的手势列表
        
        Returns:
            str: 生成的文本
        """
        # 方案2：按语法规则组合（待实现）
        # 例如：[我, 爱, 你] → "我爱你"（而不是"我你爱"）
        
        # 当前先使用简单拼接
        return self.generate_text(classified_gestures)


# 全局文本生成器实例（单例模式）
_text_generator_instance: Optional[TextGenerator] = None


def get_text_generator() -> TextGenerator:
    """
    获取全局文本生成器实例（单例模式）
    
    Returns:
        TextGenerator: 文本生成器实例
    """
    global _text_generator_instance
    
    if _text_generator_instance is None:
        _text_generator_instance = TextGenerator()
    
    return _text_generator_instance

