"""
数据采集API - 用于收集手势训练数据
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/data", tags=["数据采集"])


class CollectRequest(BaseModel):
    """数据采集请求"""
    gesture_name: str  # 手势名称（如：hello, thank_you）
    vector: List[float]  # 63维关键点向量


@router.post("/collect")
async def collect_gesture_data(request: CollectRequest):
    """
    采集手势训练数据
    
    使用方式：
    1. 前端调用此接口，传入手势名称和63维向量
    2. 数据会自动保存到 data/sign_data.json
    3. 每个手势建议采集10-20条数据
    """
    try:
        # 验证向量维度
        if len(request.vector) != 63:
            raise HTTPException(
                status_code=400,
                detail=f"向量维度错误：期望63维，实际{len(request.vector)}维"
            )
        
        # 数据文件路径
        data_dir = Path("data")
        data_dir.mkdir(exist_ok=True)
        data_file = data_dir / "sign_data.json"
        
        # 加载现有数据
        if data_file.exists():
            with open(data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {}
        
        # 添加新数据
        if request.gesture_name not in data:
            data[request.gesture_name] = []
        
        data[request.gesture_name].append(request.vector)
        
        # 保存数据
        with open(data_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        count = len(data[request.gesture_name])
        logger.info(f"已采集 {request.gesture_name} 手势数据，当前数量：{count}")
        
        return {
            "status": "success",
            "message": f"数据已保存：{request.gesture_name}（共{count}条）",
            "gesture_name": request.gesture_name,
            "count": count
        }
        
    except Exception as e:
        logger.error(f"数据采集失败: {e}")
        raise HTTPException(status_code=500, detail=f"数据采集失败: {str(e)}")


@router.get("/stats")
async def get_collection_stats():
    """
    获取数据采集统计信息
    """
    try:
        data_file = Path("data/sign_data.json")
        
        if not data_file.exists():
            return {
                "status": "success",
                "message": "暂无采集数据",
                "gestures": {}
            }
        
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        stats = {
            gesture_name: len(vectors)
            for gesture_name, vectors in data.items()
        }
        
        return {
            "status": "success",
            "message": "数据统计",
            "gestures": stats,
            "total_gestures": len(stats),
            "total_samples": sum(stats.values())
        }
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

