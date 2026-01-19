"""
系统诊断脚本
用于检查系统是否能正常启动
"""
import sys
import os
from pathlib import Path

print("="*60)
print("系统诊断工具")
print("="*60)

# 1. 检查Python版本
print("\n[1] Python版本:")
print(f"   版本: {sys.version}")
print(f"   路径: {sys.executable}")

# 2. 检查工作目录
print("\n[2] 当前工作目录:")
print(f"   {os.getcwd()}")

# 3. 检查必要的包
print("\n[3] 检查必要的Python包:")
required_packages = [
    'fastapi',
    'uvicorn',
    'sqlalchemy',
    'pydantic',
    'cv2',
    'numpy',
    'ultralytics',
    'torch'
]

for package in required_packages:
    try:
        if package == 'cv2':
            import cv2
            print(f"   ✓ {package} (版本: {cv2.__version__})")
        elif package == 'ultralytics':
            from ultralytics import YOLO
            print(f"   ✓ {package} (已安装)")
        else:
            mod = __import__(package)
            version = getattr(mod, '__version__', '未知')
            print(f"   ✓ {package} (版本: {version})")
    except ImportError as e:
        print(f"   ✗ {package} - 未安装或导入失败: {e}")

# 4. 检查目录结构
print("\n[4] 检查目录结构:")
required_dirs = [
    'app',
    'app/api',
    'app/models',
    'app/services',
    'app/websocket'
]

current_dir = Path(__file__).parent
for dir_path in required_dirs:
    full_path = current_dir / dir_path
    if full_path.exists():
        print(f"   ✓ {dir_path}/")
    else:
        print(f"   ✗ {dir_path}/ - 不存在")

# 5. 检查关键文件
print("\n[5] 检查关键文件:")
required_files = [
    'main.py',
    'app/__init__.py',
    'app/api/__init__.py',
    'app/api/auth.py',
    'app/api/realtime_detection.py',
    'app/services/realtime_detection_service.py',
    'app/models/database.py',
    'app/models/models.py'
]

for file_path in required_files:
    full_path = current_dir / file_path
    if full_path.exists():
        print(f"   ✓ {file_path}")
    else:
        print(f"   ✗ {file_path} - 不存在")

# 6. 尝试导入主应用
print("\n[6] 尝试导入主应用:")
try:
    sys.path.insert(0, str(current_dir))
    from app.api import auth, events, dashboard, websocket_router, comments, realtime_detection
    print("   ✓ 基本路由导入成功")
except Exception as e:
    print(f"   ✗ 导入失败: {e}")
    import traceback
    traceback.print_exc()

# 7. 尝试导入服务
print("\n[7] 尝试导入检测服务:")
try:
    from app.services.realtime_detection_service import get_detection_service
    print("   ✓ 检测服务导入成功")
except Exception as e:
    print(f"   ✗ 导入失败: {e}")
    import traceback
    traceback.print_exc()

# 8. 检查模型文件
print("\n[8] 检查模型文件:")
model_paths = [
    Path(r"C:\Users\小张\data\transformer\jupyter_gpu_test\train_gpu_1768544087\weights\best.pt"),
]

for model_path in model_paths:
    if model_path.exists():
        size = model_path.stat().st_size / (1024 * 1024)  # MB
        print(f"   ✓ {model_path.name} - 存在 ({size:.2f} MB)")
    else:
        print(f"   ✗ {model_path} - 不存在")

print("\n" + "="*60)
print("诊断完成")
print("="*60)
print("\n如果看到✗标记，请检查相应的文件或包。")
print("如果所有检查都通过但仍然无法启动，请检查:")
print("1. 端口是否被占用 (8000)")
print("2. 数据库连接是否正常")
print("3. 查看具体的错误日志")



