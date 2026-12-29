@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" || (pause & exit /b 1)
)
start "" /d "%~dp0pet" "%~dp0.venv\Scripts\pythonw.exe" taskbar_roomba.py
for %%F in (jarvis-desktop.exe Jarvis.exe) do if exist "app\desktop\src-tauri\target\release\%%F" (
  start "" "app\desktop\src-tauri\target\release\%%F"
  exit /b 0
)
echo Desktop app is not built yet. Build it with:
echo   powershell -ExecutionPolicy Bypass -File setup.ps1 -App
echo The pet is running. Starting only the AI hub in this window.
".venv\Scripts\python.exe" -m jarvis_hub serve
