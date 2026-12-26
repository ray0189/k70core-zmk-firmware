@echo off
REM Double-click to open the K70 firmware flasher window (no console).
REM Uses the windowed Python launcher so the system Python (with hid) runs.
where pyw >nul 2>nul && (start "" pyw "%~dp0flash_gui.pyw") || (start "" pythonw "%~dp0flash_gui.pyw")
