#!/usr/bin/env python3
"""
摄像头权限检查工具
用于诊断 macOS 上的摄像头权限问题
"""
import cv2
import sys
import platform

def check_camera():
    print("=" * 60)
    print("摄像头权限检查工具")
    print("=" * 60)
    
    print(f"\n系统信息:")
    print(f"  操作系统: {platform.system()} {platform.release()}")
    print(f"  Python 版本: {sys.version.split()[0]}")
    print(f"  OpenCV 版本: {cv2.__version__}")
    
    print(f"\n检查可用摄像头...")
    # 检查可用的摄像头
    available_cameras = []
    for i in range(5):  # 检查前5个摄像头索引
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                available_cameras.append(i)
                print(f"  ✓ 摄像头 {i}: 可用")
            cap.release()
        else:
            cap.release()
    
    if not available_cameras:
        print("  ❌ 未找到可用的摄像头")
        print("\n可能的原因：")
        print("  1. 摄像头权限未授予")
        print("  2. 摄像头被其他应用占用")
        print("  3. 没有连接摄像头设备")
        print("\n解决方案：")
        print("  1. 打开 系统设置 > 隐私与安全性 > 摄像头")
        print("  2. 确保 '终端' (Terminal) 已启用")
        print("  3. 如果没有看到终端，请重新运行此脚本")
        print("  4. 关闭可能占用摄像头的其他应用（Zoom、FaceTime 等）")
        return False
    else:
        print(f"\n✓ 找到 {len(available_cameras)} 个可用摄像头: {available_cameras}")
        return True

if __name__ == "__main__":
    try:
        success = check_camera()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

