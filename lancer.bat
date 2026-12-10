@echo off
REM Lance l'interface : installe l'environnement au premier lancement, puis ouvre le navigateur.
cd /d "%~dp0"
chcp 65001 >nul

where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.10 ou plus recent est necessaire : https://www.python.org/downloads/
    echo Pendant l'installation, cocher "Add python.exe to PATH".
    pause
    exit /b 1
)

if not exist .venv (
    echo Creation de l'environnement Python...
    python -m venv .venv
)
call .venv\Scripts\activate.bat

echo Installation des dependances (plusieurs minutes la premiere fois)...
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo L'installation des dependances a echoue.
    pause
    exit /b 1
)
python -m pip install --quiet edsnlp >nul 2>nul

python scripts\telecharger_modeles.py

echo.
echo L'interface s'ouvre dans le navigateur. Fermer cette fenetre pour l'arreter.
python -m streamlit run app.py
pause
