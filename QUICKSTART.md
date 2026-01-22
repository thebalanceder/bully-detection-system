# Quick Start Guide

## System Overview

The Bullying Prevention & Handling System is a complete full-stack application containing the following core features:

1. ✅ **Alert Reception & Real-time Push** - WebSocket real-time reception of AI server alert messages.
2. ✅ **Review Panel** - Video/Audio playback, annotation feedback, multi-event panel.
3. ✅ **Event Management** - Event archiving, process tracking, internal communication.
4. ✅ **Dashboard & Statistics** - Real-time charts and data analysis.
5. ✅ **Privacy & Security** - RBAC access control, data encryption, operation auditing.

## Quick Start

### 1. Backend Startup

```bash
# Enter backend directory
cd backend

# Install dependencies
pip install -r requirements.txt

# Initialize database (Create tables and default admin)
cd ../database
python init_db.py

# Return to backend directory
cd ../backend

# Start service
python main.py
# Or use uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Default Admin Account:**
- Username: `admin`
- Password: `admin123`
- ⚠️ Please change the default password immediately in production!

### 2. Frontend Startup

```bash
# Enter frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend will start at `http://localhost:3000`.

## System Feature Description

### 1. Alert Reception & Real-time Push

**API Endpoints:**
- `POST /api/events/alert` - AI server sends alert message
- `WS /ws?token={token}` - WebSocket real-time push

**Message Format:**
```json
{
  "event_id": "EVENT_20240101_001",
  "occurred_at": "2024-01-01T10:00:00",
  "location": "3rd Floor Corridor",
  "event_type": "Physical Conflict",
  "confidence": 0.85,
  "video_urls": ["http://example.com/video1.mp4"],
  "audio_urls": ["http://example.com/audio1.wav"],
  "video_segments": {
    "0": {"start": 0, "end": 10, "description": "First 10s"}
  }
}
```

### 2. Review Panel

**Features:**
- Left side event list sorted by priority.
- Right side event details and video/audio segments.
- Supports three review results: Confirm Bullying, Confirm Playful, False Alarm.
- Feedback data loops back to AI training set.

**Path:** `/review`

### 3. Event Management

**Features:**
- Event list query and filtering.
- Event status management (Pending → Investigating → Parent Interviewed → Psychological Intervention → Resolved).
- Internal collaboration comment system.
- Process flow timeline.

**Path:** `/events`

### 4. Dashboard

**Statistics:**
- Total Alerts, False Alarm Rate.
- Pending Events, Resolved Events.
- Average Processing Time.
- Event Type Distribution (Pie Chart).
- High-frequency Locations (Bar Chart).
- Event Time Distribution (Line Chart).

**Path:** `/dashboard`

### 5. Privacy & Security

**RBAC Access Control:**
- **Admin** - All permissions.
- **Principal** - View all events.
- **Psychologist** - Broader permissions.
- **Class Teacher/Teacher** - View only responsible areas.

**Security Features:**
- JWT Authentication.
- Encrypted Data Storage.
- Video Face Blurring.
- Complete Operation Audit Logs.

## Database Models

### Core Table Structure

1. **users** - User Table
   - Role: Admin, Principal, Psychologist, Class Teacher, Teacher
   - Responsible Areas: JSON Array

2. **events** - Event Table
   - Event ID, Time, Location, Type
   - Media Resource URLs
   - Status, Priority
   - Review Result

3. **event_reviews** - Review Record Table
   - Review Result and Notes
   - Feedback Data (for AI training)

4. **process_logs** - Process Log Table
   - Status Change Records
   - Operator and Time

5. **event_comments** - Event Comments
   - Internal Communication

6. **audit_logs** - Audit Logs
   - All Operation Records
   - IP Address, User Agent

## API Documentation

After starting backend, visit `http://localhost:8000/docs` to view Swagger API documentation.

## Environment Configuration

### Backend Environment Variables

Create `backend/.env` file:

```env
DATABASE_URL=sqlite:///./bullying_prevention.db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### Frontend Environment Variables

Create `frontend/.env` file:

```env
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_WS_URL=ws://localhost:8001/ws
```

## Test AI Alert Reception

Use the following Python script to test:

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

## F.A.Q

### Q: Database Connection Failed
A: Check `DATABASE_URL` config, ensure database service is running.

### Q: WebSocket Connection Failed
A: Check if WebSocket server is started, token is valid.

### Q: Frontend cannot access API
A: Check `REACT_APP_API_URL` config and backend CORS settings.

### Q: Insufficient Permissions
A: Check user role and responsible area configuration.

## Next Steps

1. Configure Production Database (PostgreSQL).
2. Set up HTTPS and Domain.
3. Configure AI Server Connection.
4. Set up Scheduled Backups.
5. Configure Log Monitoring.

## Support

For more details:
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [README](README.md)
