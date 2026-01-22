# Bullying Prevention System

## 📍 Code Location

All code is located at: `c:\Users\USER-PC\Downloads\bullying_prevention_system\`

## Project Overview

This system aims to build a complete campus bullying prevention and handling platform. It uses AI analysis technology to monitor campus safety events in real-time and provides tools for educators to efficiently review, handle, and manage these events.

## System Architecture

### Tech Stack

**Backend:**
- FastAPI (Python 3.9+)
- WebSocket (Real-time Push)
- SQLAlchemy (ORM)
- SQLite/PostgreSQL (Database)
- JWT (Authentication)
- AES Encryption (Data Security)

**Frontend:**
- React 18+
- WebSocket Client
- Ant Design
- ECharts (Data Visualization)
- React Player (Video Playback)

## 🚀 Quick Start

### Step 1: Initialize Database

```bash
# Enter database directory
cd c:\Users\USER-PC\Downloads\bullying_prevention_system\database

# Run initialization script (creates tables and default admin)
python init_db.py
```

**Default Admin Account:**
- Username: `admin`
- Password: `admin123`
- ⚠️ **Please change the default password immediately!**

### Step 2: Start Backend Service

```bash
# Enter backend directory
cd c:\Users\USER-PC\Downloads\bullying_prevention_system\backend

# Install dependencies (first time only)
pip install -r requirements.txt

# Start service
python main.py
```

Backend will start at `http://localhost:8000`.

### Step 3: Start Frontend Service

Open a **NEW terminal window**:

```bash
# Enter frontend directory
cd c:\Users\USER-PC\Downloads\bullying_prevention_system\frontend

# Install dependencies (first time only)
npm install

# Start frontend
npm start
```

Frontend will start at `http://localhost:3000`, and the browser will open automatically.

### Login to System

1. Open browser and visit `http://localhost:3000`
2. Login with default admin account:
   - Username: `admin`
   - Password: `admin123`

## 📁 Project Structure

```
bullying_prevention_system/
├── backend/                    # Backend Code
│   ├── app/
│   │   ├── api/               # API Routes
│   │   │   ├── auth.py        # Auth Interface
│   │   │   ├── events.py      # Event Management Interface
│   │   │   ├── dashboard.py   # Dashboard Interface
│   │   │   ├── comments.py    # Comments Interface
│   │   │   └── websocket_router.py  # WebSocket Routes
│   │   ├── models/            # Data Models
│   │   │   ├── database.py    # Database Connection
│   │   │   └── models.py      # Data Table Models
│   │   ├── schemas/           # Pydantic Schemas
│   │   ├── services/          # Business Logic
│   │   ├── websocket/         # WebSocket Handling
│   │   └── security/          # Security (Encryption, Auth)
│   ├── main.py                # Main Entry File
│   └── requirements.txt       # Python Dependencies
├── frontend/                   # Frontend Code
│   ├── src/
│   │   ├── components/        # React Components
│   │   ├── pages/             # Page Components
│   │   │   ├── Login.js       # Login Page
│   │   │   ├── ReviewPanel.js # Review Panel
│   │   │   ├── EventManagement.js  # Event Management
│   │   │   └── Dashboard.js   # Dashboard
│   │   ├── services/          # API Services
│   │   ├── context/           # React Context
│   │   └── hooks/             # Custom Hooks
│   └── package.json           # Frontend Dependencies
├── database/
│   └── init_db.py             # Database Init Script
├── docs/                       # Documentation
│   ├── API_DOCUMENTATION.md   # API Documentation
│   └── DEPLOYMENT.md          # Deployment Guide
├── README.md                   # This File
└── QUICKSTART.md              # Quick Start Guide
```

## 🎯 Core Features

### 1. Alert Reception & Real-time Push
- WebSocket Real-time Connection
- AI Server Alert Message Reception
- Low Latency Message Push

### 2. Review Panel (`/review`)
- Multi-event Panel (Sorted by Priority)
- Video/Audio Segment Playback
- Annotation Feedback (Confirm Bullying / Confirm Playful / False Alarm)
- Feedback Data Loop to AI Training Set

### 3. Event Management (`/events`)
- Event Archiving & Querying
- Process Tracking (Pending → Investigating → Parent Interviewed → Psychological Intervention → Resolved)
- Internal Communication System

### 4. Dashboard (`/dashboard`)
- Real-time Statistics
- Event Type Distribution Charts
- High-frequency Location & Time Analysis

### 5. Privacy & Security
- RBAC Access Control (Admin, Principal, Psychologist, Class Teacher, Teacher)
- Encrypted Data Storage
- Video Face Blurring
- Operation Audit Logs

## 🔧 Configuration

### Backend Environment Variables (Optional)

Create `.env` file in `backend/` directory (defaults will be used if not created):

```env
DATABASE_URL=sqlite:///./bullying_prevention.db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### Frontend Environment Variables (Optional)

Create `.env` file in `frontend/` directory:

```env
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8001/ws
```

## 📖 User Guide

### Test AI Alert Reception

Use the following Python script to test alert reception:

```python
import requests
import json
from datetime import datetime

url = "http://localhost:8000/api/events/alert"
alert_data = {
    "event_id": f"TEST_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
    "occurred_at": datetime.now().isoformat(),
    "location": "3rd Floor Corridor",
    "event_type": "Physical Conflict",
    "confidence": 0.85,
    "video_urls": ["http://example.com/video1.mp4"],
    "audio_urls": [],
    "video_segments": {
        "0": {"start": 0, "end": 10, "description": "First 10s"}
    },
    "metadata": {}
}

response = requests.post(url, json=alert_data, params={"api_key": "test"})
print(response.json())
```

### Access API Documentation

After starting backend, visit `http://localhost:8000/docs` to view Swagger API documentation.

## 📚 More Documentation

- [Quick Start Guide](QUICKSTART.md) - Detailed usage instructions
- [API Documentation](docs/API_DOCUMENTATION.md) - Complete API interface description
- [Deployment Guide](docs/DEPLOYMENT.md) - Production deployment guide

## ⚠️ Notes

1. **Must initialize database first** (Run `database/init_db.py`)
2. **Change default admin password ASAP**
3. **Use strong passwords and encryption keys in production**
4. **Recommend PostgreSQL for production** (SQLite used for development)

## 🐛 F.A.Q

### Q: Database Connection Failed
A: Check if `python database/init_db.py` has been run.

### Q: Frontend cannot connect to Backend
A: Ensure backend is running at `http://localhost:8000` and check firewall settings.

### Q: WebSocket Connection Failed
A: Check WebSocket route configuration and ensure token is valid.

### Q: Insufficient Permissions
A: Login with admin account, or check user role and responsible area configuration.

## 📝 License

MIT License
