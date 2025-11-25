#!/usr/bin/env python3
"""
手语识别模型训练脚本（极简版）
使用SVM模型，每个手势仅需10-20条数据
"""
import json
import numpy as np
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report
import joblib
from pathlib import Path
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


def load_data(data_path: str):
    """加载训练数据"""
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    X = []
    y = []
    label_map = {}
    label_map_reverse = {}
    
    # 生成标签映射
    for idx, sign_name in enumerate(sorted(data.keys())):
        label_map[sign_name] = idx
        label_map_reverse[idx] = sign_name
    
    # 生成特征矩阵和标签向量
    for sign_name, vectors in data.items():
        for vec in vectors:
            if len(vec) == 63:  # 确保是63维向量
                X.append(vec)
                y.append(label_map[sign_name])
    
    return np.array(X), np.array(y), label_map, label_map_reverse


def train_model(X, y, test_size=0.2, random_state=42):
    """训练SVM模型"""
    # 数据标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # 划分训练集和测试集
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=test_size, random_state=random_state
    )
    
    # 训练模型
    model = SVC(kernel="rbf", probability=True, random_state=random_state)
    model.fit(X_train, y_train)
    
    # 评估模型
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"训练集大小：{len(X_train)}")
    print(f"测试集大小：{len(X_test)}")
    print(f"模型测试准确率：{accuracy:.2%}")
    print("\n分类报告：")
    print(classification_report(y_test, y_pred))
    
    return model, scaler, accuracy


def save_model(model, scaler, label_map_reverse, output_dir="models"):
    """保存模型和相关文件"""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # 保存模型
    joblib.dump(model, output_path / "sign_recognition_model.pkl")
    print(f"✓ 模型已保存：{output_path / 'sign_recognition_model.pkl'}")
    
    # 保存scaler
    joblib.dump(scaler, output_path / "scaler.pkl")
    print(f"✓ Scaler已保存：{output_path / 'scaler.pkl'}")
    
    # 保存标签映射
    with open(output_path / "label_map.json", "w", encoding="utf-8") as f:
        json.dump(label_map_reverse, f, ensure_ascii=False, indent=2)
    print(f"✓ 标签映射已保存：{output_path / 'label_map.json'}")


def main():
    """主函数"""
    # 配置路径
    data_path = "data/sign_data.json"  # 训练数据路径
    output_dir = "models"  # 模型输出目录
    
    print("=" * 60)
    print("手语识别模型训练（极简版）")
    print("=" * 60)
    
    # 检查数据文件
    if not Path(data_path).exists():
        print(f"❌ 错误：训练数据文件不存在: {data_path}")
        print("\n请先采集训练数据，参考：")
        print("1. 使用前端页面采集手势数据")
        print("2. 或使用API接口 /api/translation/collect 采集数据")
        print("3. 将数据保存为 data/sign_data.json")
        return
    
    # 1. 加载数据
    print("\n[1/4] 加载训练数据...")
    try:
        X, y, label_map, label_map_reverse = load_data(data_path)
        print(f"✓ 加载完成：{len(X)} 条数据，{len(label_map)} 个手势类别")
        print(f"  手势类别：{list(label_map.keys())}")
    except Exception as e:
        print(f"❌ 加载数据失败: {e}")
        return
    
    if len(X) == 0:
        print("❌ 错误：训练数据为空")
        return
    
    # 2. 训练模型
    print("\n[2/4] 训练SVM模型...")
    try:
        model, scaler, accuracy = train_model(X, y)
    except Exception as e:
        print(f"❌ 训练失败: {e}")
        return
    
    # 3. 保存模型
    print("\n[3/4] 保存模型...")
    try:
        save_model(model, scaler, label_map_reverse, output_dir)
    except Exception as e:
        print(f"❌ 保存失败: {e}")
        return
    
    # 4. 完成
    print("\n[4/4] 训练完成！")
    print("=" * 60)
    print(f"模型准确率：{accuracy:.2%}")
    print(f"模型文件：{output_dir}/sign_recognition_model.pkl")
    print("=" * 60)


if __name__ == "__main__":
    main()

