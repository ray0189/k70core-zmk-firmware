@echo off
REM Double-click launcher for the K70 firmware flasher.
REM Uses the Windows "py" launcher so the system Python (with the hid module) runs.
cd /d "%~dp0"
py flash.py %*
if errorlevel 1 (
  echo.
  echo If you saw "py is not recognized", install Python from python.org,
  echo or run:  python flash.py
  pause
)
pause
