@echo off
rem Abre o widget sem janela de terminal
cd /d "%~dp0.."
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m app.ui.widget
) else (
    start "" pythonw -m app.ui.widget
)
