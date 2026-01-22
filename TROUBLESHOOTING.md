# System Troubleshooting Guide

## If the system fails to start, please check the following:

### 1. Run System Diagnostic Script

```bash
cd bullying_prevention_system/backend
python check_system.py
```

This script checks:
- Python version and environment
- Required Python packages
- Directory structure integrity
- Key file existence
- Imports
- Model file existence

### 2. Check Backend Startup

#### Method 1: Run main.py directly
```bash
cd bullying_prevention_system/backend
python main.py
```

#### Method 2: Use uvicorn
```bash
cd bullying_prevention_system/backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Check Error Messages:**
- Import Error: Check which package is missing.
- Syntax Error: Check corresponding Python files.
- Database Connection Error: Check database configuration.

### 3. Check Frontend Startup

```bash
cd bullying_prevention_system/frontend
npm start
```

**Common Frontend Issues:**
- `Module not found`: Run `npm install` to re-install dependencies.
- Compile Error: Check JavaScript/JSX syntax.
- Port Occupied: Check if port 3000 is occupied.

### 4. Common Errors & Solutions

#### Error 1: ModuleNotFoundError
**Issue**: Missing Python package.
**Solution**: 
```bash
pip install -r requirements.txt
```

#### Error 2: ImportError
**Issue**: Incorrect import path or file missing.
**Solution**: 
- Check file path correctness.
- Check if `__init__.py` exists.
- Check Python path settings.

#### Error 3: Port Occupied
**Issue**: Port 8000 or 3000 is used.
**Solution**:
```bash
# Windows check port
netstat -ano | findstr :8000
# Kill process
taskkill /PID <PID> /F
```

#### Error 4: Database Connection Error
**Issue**: Database file missing or path incorrect.
**Solution**:
- Check database file path.
- Run initialization script: `python init_database.py`

#### Error 5: Frontend Compile Error
**Issue**: JS syntax error or missing dependency.
**Solution**:
```bash
cd frontend
npm install
npm start
```

### 5. Rapid Recovery Plan

If all methods fail, try:

1. **Revert to last working version**:
   - Check git history.
   - Or restore from backup.

2. **Minimal Startup**:
   - Comment out newly added routes.
   - Keep only basic features.

3. **Check recently modified files**:
   - `backend/main.py`
   - `backend/app/api/realtime_detection.py`
   - `backend/app/services/realtime_detection_service.py`
   - `frontend/src/pages/RealtimeDetection.js`

### 6. Get Detailed Error Info

**Backend Error**:
```bash
python main.py
# Or
uvicorn main:app --log-level debug
```

**Frontend Error**:
- Open Browser DevTools (F12).
- Check Console tab for errors.
- Check Network tab for failed requests.

### 7. Temporarily Disable New Features

If Real-time Detection causes issues:

In `backend/main.py` comment out:
```python
# app.include_router(realtime_detection.router, prefix="/api")
```

In Frontend `src/App.js` comment out:
```javascript
// import RealtimeDetection from './pages/RealtimeDetection';
// <Route path="realtime" element={<RealtimeDetection />} />
```

### 8. Contact Support

If issues persist, please provide:
1. Output of `check_system.py`.
2. Backend startup error logs.
3. Frontend browser console errors.
4. Recent modifications made.
