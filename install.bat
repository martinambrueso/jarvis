@echo off
echo ============================================
echo  Jarvis Assistant - Installer
echo ============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no esta instalado. Instala Python 3.11+ desde python.org
    pause
    exit /b 1
)

echo [1/4] Creando virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat

echo [2/4] Actualizando pip...
python -m pip install --upgrade pip

echo [3/4] Instalando dependencias...
pip install -r requirements.txt

echo [4/4] Configurando entorno...
if not exist .env (
    copy .env.example .env
    echo    Archivo .env creado. Edita las API keys antes de ejecutar.
)

if not exist data mkdir data
if not exist data\notes mkdir data\notes

echo.
echo ============================================
echo  Instalacion completa!
echo.
echo  Para ejecutar:
echo    .venv\Scripts\activate
echo    python main.py
echo.
echo  No olvides configurar tus API keys en .env
echo ============================================
pause
