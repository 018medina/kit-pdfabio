@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  === Gerando o KitPDFabio.exe ===
echo.

where python >nul 2>nul
if errorlevel 1 goto sem_python

if not exist .venv (
    echo [1/3] Criando ambiente isolado...
    python -m venv .venv
    if errorlevel 1 goto erro
)
call .venv\Scripts\activate.bat
if errorlevel 1 goto erro

echo [2/3] Instalando bibliotecas - unica etapa que usa internet...
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 goto erro

echo [3/3] Gerando o executavel - leva 1 a 3 minutos...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name KitPDFabio ^
    --icon assets\icone.ico ^
    --add-data "assets;assets" ^
    --collect-all customtkinter ^
    --collect-all tkinterdnd2 ^
    --hidden-import PIL._tkinter_finder ^
    app.py
if errorlevel 1 goto erro

echo.
echo  Pronto! O programa esta em: dist\KitPDFabio.exe
echo  Esse e o unico arquivo que voce precisa mandar.
echo.
explorer dist
pause
exit /b 0

:sem_python
echo Python nao encontrado.
echo Instale em https://www.python.org/downloads/ e marque a opcao "Add python.exe to PATH".
pause
exit /b 1

:erro
echo.
echo Ocorreu um erro. Veja as mensagens acima.
pause
exit /b 1
