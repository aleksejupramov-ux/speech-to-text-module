@echo off
cd /d "%~dp0"
echo Запуск сервера...
start http://127.0.0.1:8000
call venv\Scripts\activate.bat
python -m uvicorn main:app --port 8000
pause
