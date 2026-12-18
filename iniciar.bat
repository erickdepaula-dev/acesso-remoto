@echo off
cd /d "%~dp0"
echo Acesso Remoto rodando. Feche esta janela para parar.
".venv\Scripts\python.exe" server.py
pause
