@echo off
REM Abre el servicio de minería (Python) y el sistema web (Node) en dos ventanas
cd /d "%~dp0"
start "Analitica Python" cmd /k python ml\app.py
start "Sistema Node" cmd /k npm start
timeout /t 5 >nul
start http://localhost:5000
