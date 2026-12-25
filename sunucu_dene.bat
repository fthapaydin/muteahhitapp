@echo off
rem Sunucuyu bu bilgisayarda deneme icin acar. Fis okuma ornek kipindedir (gercek okumaz).
cd /d "%~dp0sunucu"
if not defined FIS_OKUMA if not defined ANTHROPIC_API_KEY set FIS_OKUMA=ornek
.venv\Scripts\python -m uvicorn app.main:app --port 8000
