@echo off
echo ========================================
echo     JARVIS AI Assistant - Auto Launch
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found! Installing...
    start https://www.python.org/downloads/
    pause
    exit /b 1
)

echo ✅ Python found

REM Install requirements
echo.
echo 📦 Installing/updating dependencies...
pip install pillow pyttsx3 speechrecognition requests psutil pyserial >nul 2>&1

echo.
echo 🚀 Launching JARVIS...
echo.

REM Run JARVIS
python jarvis_integrated.py

echo.
echo 👋 JARVIS closed
pause