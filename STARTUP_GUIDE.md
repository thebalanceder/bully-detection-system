# Bullying Prevention System - Quick Startup Guide

==========================================
Code Location:
c:\Users\USER-PC\Downloads\bullying_prevention_system\

==========================================
Step 1: Initialize Database
==========================================
1. Open Command Prompt/Terminal
2. Navigate to the database directory:
   cd c:\Users\USER-PC\Downloads\bullying_prevention_system\database
3. Run the initialization script:
   python init_db.py

This will create database tables and a default admin account:
  Username: admin
  Password: admin123

==========================================
Step 2: Start Backend Service
==========================================
1. Open Command Prompt/Terminal
2. Navigate to the backend directory:
   cd c:\Users\USER-PC\Downloads\bullying_prevention_system\backend
3. Install dependencies (first time only):
   pip install -r requirements.txt
4. Start the backend service:
   python main.py

Backend will start at http://localhost:8000
API Documentation: http://localhost:8000/docs

==========================================
Step 3: Start Frontend Service
==========================================
1. Open a NEW Command Prompt/Terminal window
2. Navigate to the frontend directory:
   cd c:\Users\USER-PC\Downloads\bullying_prevention_system\frontend
3. Install dependencies (first time only):
   npm install
4. Start the frontend service:
   npm start

Frontend will start at http://localhost:3000
The browser will open automatically.

==========================================
Step 4: Login to System
==========================================
1. Access http://localhost:3000 in your browser
2. Login with the default admin account:
   Username: admin
   Password: admin123
3. After login, you can use the following features:
   - Review Panel: View and review alert events
   - Event Management: Manage event status and workflows
   - Dashboard: View statistics and charts

==========================================
System Features
==========================================
1. Alert Reception & Real-time Push - Receive alerts from AI server
2. Review Panel - Video playback, annotation feedback, multi-event processing
3. Event Management - Event archiving, process tracking, internal communication
4. Dashboard - Statistical charts and data analysis
5. Privacy & Security - Access control, data encryption, operation auditing

==========================================
Important Notes
==========================================
1. You MUST initialize the database before the first run.
2. Change the default admin password as soon as possible.
3. Backend and Frontend must run in separate terminal windows.
4. Ensure Python 3.9+ and Node.js 16+ are installed.

==========================================
Having Issues?
==========================================
Check the following documents:
- README.md - Complete documentation
- QUICKSTART.md - Detailed startup guide
- docs/API_DOCUMENTATION.md - API documentation
- docs/DEPLOYMENT.md - Deployment guide
