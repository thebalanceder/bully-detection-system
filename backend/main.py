import os
import sys
from pathlib import Path

# 添加当前目录到路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Campus Bullying Prevention System", version="1.0.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境中应限制为前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 导入路由
from app.api import auth, events, dashboard, websocket_router, comments, realtime_detection, sensors, multimodal

# 包含路由
app.include_router(auth.router, prefix="/api/auth")
app.include_router(events.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(websocket_router.router)
app.include_router(realtime_detection.router, prefix="/api")
app.include_router(sensors.router, prefix="/api")
app.include_router(multimodal.router, prefix="/api")

# 可选导入摄像头测试路由（如果文件存在）
try:
    from app.api import camera_test
    app.include_router(camera_test.router, prefix="/api")
except ImportError:
    pass  # 摄像头测试路由是可选的

@app.get("/")
def read_root():
    return {"message": "Campus Bullying Prevention System API", "version": "1.0.0"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": "2026-01-15T03:30:00Z"}

# 为了兼容性，也添加旧的路由
@app.post("/api/login")
async def legacy_login():
    return {"detail": "请使用 /api/auth/login 端点"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
