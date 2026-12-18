@echo off
schtasks /End /TN "AcessoRemoto" >nul 2>&1
schtasks /Delete /F /TN "AcessoRemoto" && echo Autoinicio removido.
pause
