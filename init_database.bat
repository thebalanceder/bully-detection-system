@echo off
REM 数据库初始化脚本（Windows）

cd /d "%~dp0database"
python init_db.py
pause





