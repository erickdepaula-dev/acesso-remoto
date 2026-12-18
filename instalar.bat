@echo off
cd /d "%~dp0"
echo Criando ambiente Python e instalando dependencias...
py -3 -m venv .venv 2>nul || python -m venv .venv || goto erro
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erro
echo.
echo Pronto! Agora rode definir-senha.bat
pause
exit /b 0
:erro
echo Falhou. Confira se o Python 3 esta instalado (marque "Add python.exe to PATH").
pause
exit /b 1
