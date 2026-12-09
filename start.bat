@echo off
cd /d "%~dp0"
start "" /min cmd /c "timeout /t 8 >nul & start http://localhost:8501"
.venv\Scripts\streamlit.exe run app\streamlit_app.py
