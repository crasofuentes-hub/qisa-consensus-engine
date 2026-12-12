@echo off
setlocal
cd /d "%~dp0"
if not exist "QISA.pyz" goto missing
py -3 -I -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if not errorlevel 1 goto launcher
python -I -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if not errorlevel 1 goto interpreter
echo QISA requiere Python 3.11 o posterior. Instala Python y vuelve a abrir este archivo.
pause
exit /b 1
:launcher
py -3 -I -B QISA.pyz serve --open
goto end
:interpreter
python -I -B QISA.pyz serve --open
goto end
:missing
echo Extrae todos los archivos del ZIP antes de iniciar QISA.
pause
exit /b 1
:end
if errorlevel 1 pause
