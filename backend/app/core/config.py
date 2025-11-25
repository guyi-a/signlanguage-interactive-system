"""
应用配置文件
从config目录下的JSON文件加载配置
"""
import json
from pathlib import Path
from typing import Dict, Optional


class Settings:
    """应用配置类"""
    
    # 应用配置
    DEBUG: bool = True
    API_PREFIX: str = "/api"


def load_config_dir(config_dir: str = "config") -> Dict:
    """
    加载config目录下的所有JSON配置文件
    返回合并后的配置字典
    """
    config_path = Path(__file__).parent.parent / config_dir
    merged_config = {}
    
    if not config_path.exists():
        return merged_config
    
    # 遍历config目录下的所有JSON文件
    for json_file in config_path.glob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
                # 合并配置（如果键冲突，后面的会覆盖前面的）
                merged_config.update(file_config)
        except Exception as e:
            print(f"Warning: Failed to load config file {json_file}: {e}")
    
    return merged_config


def get_config(key: str, default=None):
    """
    获取配置项
    """
    return json_config.get(key, default)


# 创建全局配置实例
settings = Settings()

# 加载config目录下的所有JSON配置
json_config = load_config_dir()

