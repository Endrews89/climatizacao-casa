@echo off
rem Abre o painel sem janela de terminal
cd /d "%~dp0.."
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m app.ui.painel
) else (
    start "" pythonw -m app.ui.painel
)
