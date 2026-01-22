@echo off
REM Database initialization script (Windows)

cd /d "%~dp0database"
python init_db.py
pause





