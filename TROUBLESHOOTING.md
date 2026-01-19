# 系统故障排查指南

## 如果系统无法启动，请按以下步骤检查：

### 1. 运行系统诊断脚本

```bash
cd bullying_prevention_system/backend
python check_system.py
```

这个脚本会检查：
- Python版本和环境
- 必要的Python包是否安装
- 目录结构是否完整
- 关键文件是否存在
- 导入是否正常
- 模型文件是否存在

### 2. 检查后端启动

#### 方法1: 直接运行main.py
```bash
cd bullying_prevention_system/backend
python main.py
```

#### 方法2: 使用uvicorn
```bash
cd bullying_prevention_system/backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**查看错误信息：**
- 如果出现导入错误，检查缺少哪个包
- 如果出现语法错误，检查相应的Python文件
- 如果出现数据库连接错误，检查数据库配置

### 3. 检查前端启动

```bash
cd bullying_prevention_system/frontend
npm start
```

**常见前端问题：**
- `Module not found`: 运行 `npm install` 重新安装依赖
- 编译错误: 检查JavaScript/JSX语法错误
- 端口占用: 检查3000端口是否被占用

### 4. 常见错误及解决方案

#### 错误1: ModuleNotFoundError
**问题**: 缺少Python包
**解决**: 
```bash
pip install -r requirements.txt
```

#### 错误2: ImportError
**问题**: 导入路径错误或文件不存在
**解决**: 
- 检查文件路径是否正确
- 检查`__init__.py`文件是否存在
- 检查Python路径设置

#### 错误3: 端口被占用
**问题**: 8000或3000端口已被使用
**解决**:
```bash
# Windows查看端口占用
netstat -ano | findstr :8000
# 结束进程
taskkill /PID <进程ID> /F
```

#### 错误4: 数据库连接错误
**问题**: 数据库文件不存在或路径错误
**解决**:
- 检查数据库文件路径
- 运行初始化脚本: `python init_database.py`

#### 错误5: 前端编译错误
**问题**: JavaScript语法错误或缺少依赖
**解决**:
```bash
cd frontend
npm install
npm start
```

### 5. 快速恢复方案

如果所有方法都不行，可以尝试：

1. **恢复到最后工作的版本**:
   - 检查git历史（如果有）
   - 或者备份最近修改的文件

2. **最小化启动**:
   - 注释掉新添加的路由
   - 只保留基本功能

3. **检查最近修改的文件**:
   - `backend/main.py`
   - `backend/app/api/realtime_detection.py`
   - `backend/app/services/realtime_detection_service.py`
   - `frontend/src/pages/RealtimeDetection.js`

### 6. 获取详细错误信息

**后端错误**:
```bash
python main.py
# 或者
uvicorn main:app --log-level debug
```

**前端错误**:
- 打开浏览器开发者工具 (F12)
- 查看Console标签页的错误信息
- 查看Network标签页的请求失败信息

### 7. 临时禁用新功能

如果实时检测功能导致问题，可以临时禁用：

在 `backend/main.py` 中注释掉：
```python
# app.include_router(realtime_detection.router, prefix="/api")
```

在前端 `src/App.js` 中注释掉：
```javascript
// import RealtimeDetection from './pages/RealtimeDetection';
// <Route path="realtime" element={<RealtimeDetection />} />
```

### 8. 联系支持

如果以上方法都无法解决问题，请提供：
1. `check_system.py` 的输出
2. 后端启动的错误日志
3. 前端浏览器控制台的错误信息
4. 最近做了什么修改



