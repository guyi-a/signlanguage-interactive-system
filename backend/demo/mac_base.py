import cv2
import mediapipe as mp
import time
import sys
import os

# 在 macOS 上，尝试使用 AVFoundation 后端（更好的权限支持）
if sys.platform == 'darwin':
    # 尝试设置 AVFoundation 后端
    os.environ['OPENCV_VIDEOIO_PRIORITY_MSMF'] = '0'
    os.environ['OPENCV_VIDEOIO_PRIORITY_AVFOUNDATION'] = '1'

# 1. 初始化 MediaPipe 手部组件
mp_hands = mp.solutions.hands
# Hands 是核心类：static_image_mode=False（视频流模式），max_num_hands=2（最多识别2只手）
hands = mp_hands.Hands(static_image_mode=False, max_num_hands=2, min_detection_confidence=0.5)
mp_drawing = mp.solutions.drawing_utils  # 用于绘制关键点

# 2. 打开摄像头（0 是默认摄像头）
print("正在打开摄像头...")
print("提示：如果是首次运行，macOS 可能会弹出摄像头权限请求，请点击'允许'")
print(f"OpenCV 版本: {cv2.__version__}")
print(f"可用后端: {[backend for backend in dir(cv2) if 'CAP_' in backend and 'BACKEND' in backend]}")

# 尝试使用不同的后端打开摄像头
cap = None
backends_to_try = [
    (cv2.CAP_AVFOUNDATION, "AVFoundation"),  # macOS 原生后端
    (cv2.CAP_ANY, "默认"),
]

for backend_id, backend_name in backends_to_try:
    print(f"尝试使用 {backend_name} 后端...")
    cap = cv2.VideoCapture(0, backend_id)
    if cap.isOpened():
        # 测试读取一帧
        ret, test_frame = cap.read()
        if ret:
            print(f"✓ 成功使用 {backend_name} 后端打开摄像头")
            break
        else:
            cap.release()
            cap = None
    else:
        if cap:
            cap.release()
        cap = None

# 如果上面的方法都失败了，尝试默认方法
if cap is None or not cap.isOpened():
    print("尝试使用默认方法打开摄像头...")
    cap = cv2.VideoCapture(0)

# 检查摄像头是否成功打开
if not cap.isOpened():
    print("\n❌ 错误：无法打开摄像头！")
    print("\n请尝试以下解决方案：")
    print("1. 手动授予权限：")
    print("   - 打开 系统设置 > 隐私与安全性 > 摄像头")
    print("   - 确保 '终端' (Terminal) 或你使用的应用已启用")
    print("   - 如果没有看到终端，请重新运行此脚本并点击弹出的权限请求")
    print("\n2. 检查摄像头是否被其他应用占用（如 Zoom、FaceTime 等）")
    print("\n3. 尝试重启终端后再次运行")
    print("\n4. 如果使用 VS Code 或其他 IDE，可能需要授予 IDE 的摄像头权限")
    sys.exit(1)

# 给摄像头一些时间初始化（特别是等待权限对话框）
print("等待摄像头初始化...")
time.sleep(2)  # 增加等待时间

# 测试读取一帧，确认摄像头正常工作
print("测试读取摄像头画面...")
ret, test_frame = cap.read()
if not ret:
    print("\n❌ 错误：摄像头无法读取画面！")
    print("这可能是因为：")
    print("1. 权限未正确授予 - 请检查系统设置中的摄像头权限")
    print("2. 摄像头被其他应用占用")
    print("3. 摄像头硬件问题")
    cap.release()
    sys.exit(1)

print("\n" + "="*60)
print("摄像头已成功打开！")
print("="*60)
print("\n操作说明：")
print("  • 按 'q' 键或 ESC 键退出程序")
print("  • 关闭窗口也可以退出")
print("  • 支持同时检测两只手（最多2只）")
print("  • 第一只手：绿色线条，红色关键点")
print("  • 第二只手：蓝色线条，黄色关键点")
print("  • 将手放在摄像头前即可看到手部关键点检测")
print("="*60 + "\n")

try:
    while cap.isOpened():
        # 3. 读取视频帧
        ret, frame = cap.read()
        if not ret:
            print("警告：无法读取摄像头画面，退出...")
            break  # 摄像头读取失败则退出

        # 4. 预处理：MediaPipe 要求输入是 RGB 图像，而 OpenCV 读取的是 BGR，需要转换
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # 禁用写操作（提高性能）
        rgb_frame.flags.writeable = False

        # 5. 调用 MediaPipe 检测手部关键点
        results = hands.process(rgb_frame)

        # 6. 绘制关键点（在原 BGR 帧上绘制，方便显示）
        rgb_frame.flags.writeable = True
        bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)

        if results.multi_hand_landmarks:  # 如果检测到手部
            # 为不同的手使用不同的颜色
            colors = [
                ((0, 255, 0), (0, 0, 255)),  # 第一只手：绿色线条，红色关键点
                ((255, 0, 0), (0, 255, 255)),  # 第二只手：蓝色线条，黄色关键点
            ]
            
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                # 选择颜色（如果只有一只手，使用第一种颜色）
                line_color, point_color = colors[idx % len(colors)]
                
                # 绘制关键点和连接线条（HAND_CONNECTIONS 是预设的骨骼连接）
                mp_drawing.draw_landmarks(
                    bgr_frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                    # 关键点样式
                    mp_drawing.DrawingSpec(color=point_color, thickness=2, circle_radius=3),
                    # 连接线条样式
                    mp_drawing.DrawingSpec(color=line_color, thickness=2)
                )
                
                # 在手腕位置显示手编号
                wrist = hand_landmarks.landmark[0]
                h, w, _ = bgr_frame.shape
                x, y = int(wrist.x * w), int(wrist.y * h)
                cv2.putText(bgr_frame, f"Hand {idx + 1}", (x - 30, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, line_color, 2)

        # 在画面上添加提示文字（带背景以提高可读性）
        text_y = 30
        cv2.rectangle(bgr_frame, (5, 5), (300, 90), (0, 0, 0), -1)  # 黑色背景
        cv2.rectangle(bgr_frame, (5, 5), (300, 90), (255, 255, 255), 2)  # 白色边框
        
        cv2.putText(bgr_frame, "Press 'q' or ESC to quit", (10, text_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # 显示检测状态
        if results.multi_hand_landmarks:
            hand_count = len(results.multi_hand_landmarks)
            status_text = f"Hands detected: {hand_count}/2"
            color = (0, 255, 0) if hand_count > 0 else (0, 0, 255)
            cv2.putText(bgr_frame, status_text, (10, text_y + 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        else:
            cv2.putText(bgr_frame, "No hands detected", (10, text_y + 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        # 7. 显示结果窗口
        cv2.imshow('MediaPipe Hand Detection - Press Q or ESC to quit', bgr_frame)
        
        # 支持多种退出方式：'q' 键、'Q' 键或 ESC 键
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q') or key == 27:  # 'q', 'Q' 或 ESC
            print("\n正在关闭摄像头...")
            break
except KeyboardInterrupt:
    print("\n\n用户中断（Ctrl+C），正在关闭...")
except Exception as e:
    print(f"\n发生错误: {e}")
    import traceback
    traceback.print_exc()

# 8. 释放资源
print("正在释放资源...")
if cap is not None:
    cap.release()
cv2.destroyAllWindows()
if hands is not None:
    hands.close()
print("✓ 程序已安全退出")

