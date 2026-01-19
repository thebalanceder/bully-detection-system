"""
摄像头测试脚本
用于诊断摄像头连接问题
"""
import cv2
import sys

def test_camera(index):
    """测试指定索引的摄像头"""
    print(f"\n{'='*50}")
    print(f"测试摄像头索引: {index}")
    print(f"{'='*50}")
    
    # 方法1: DirectShow (Windows)
    print(f"\n[方法1] 尝试 DirectShow 后端...")
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if cap.isOpened():
        print("✓ DirectShow 后端成功")
        ret, frame = cap.read()
        if ret and frame is not None:
            print(f"✓ 成功读取帧，分辨率: {frame.shape}")
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            print(f"  宽度: {width}, 高度: {height}, FPS: {fps}")
            cap.release()
            return True
        else:
            print("✗ 无法读取帧")
            cap.release()
    else:
        print("✗ DirectShow 后端失败")
        if cap:
            cap.release()
    
    # 方法2: 默认后端
    print(f"\n[方法2] 尝试默认后端...")
    cap = cv2.VideoCapture(index)
    if cap.isOpened():
        print("✓ 默认后端成功")
        ret, frame = cap.read()
        if ret and frame is not None:
            print(f"✓ 成功读取帧，分辨率: {frame.shape}")
            cap.release()
            return True
        else:
            print("✗ 无法读取帧")
            cap.release()
    else:
        print("✗ 默认后端失败")
        if cap:
            cap.release()
    
    return False


def list_all_cameras():
    """列出所有可用的摄像头"""
    print("\n" + "="*50)
    print("扫描可用摄像头...")
    print("="*50)
    
    available = []
    for i in range(10):
        print(f"\n检查索引 {i}...", end=" ")
        try:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    print("✓ 可用")
                    available.append(i)
                else:
                    print("✗ 打开但无法读取")
                cap.release()
            else:
                print("✗ 不可用")
        except Exception as e:
            print(f"✗ 错误: {e}")
    
    if available:
        print(f"\n\n找到 {len(available)} 个可用摄像头，索引: {available}")
        return available
    else:
        print("\n\n未找到可用摄像头")
        print("\n可能的原因：")
        print("1. 摄像头未连接")
        print("2. 摄像头被其他程序占用")
        print("3. Windows摄像头权限未开启")
        print("4. 摄像头驱动程序问题")
        return []


if __name__ == "__main__":
    print("摄像头诊断工具")
    print("="*50)
    
    # 先扫描所有摄像头
    available = list_all_cameras()
    
    # 测试指定的索引
    if len(sys.argv) > 1:
        test_index = int(sys.argv[1])
        test_camera(test_index)
    else:
        # 如果没有指定，测试索引0
        print("\n" + "="*50)
        print("测试默认摄像头（索引0）")
        print("="*50)
        if not test_camera(0):
            print("\n建议：")
            print("1. 检查Windows设置 -> 隐私 -> 相机权限")
            print("2. 关闭其他使用摄像头的应用")
            print("3. 尝试运行: python test_camera.py 1")
            print("4. 检查设备管理器中摄像头是否正常")
    
    print("\n" + "="*50)
    print("测试完成")
    print("="*50)



