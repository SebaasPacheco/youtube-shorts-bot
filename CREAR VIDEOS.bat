@echo off
chcp 65001 >nul
cd /d "%~dp0"
set /p N=Cuantos videos quieres crear? 
.venv\Scripts\python.exe crear.py --cantidad %N%
start "" "LISTOS PARA PUBLICAR"
pause
