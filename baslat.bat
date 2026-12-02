@echo off
chcp 65001 >nul
echo ===================================================
echo   Yapay Zeka Sohbet Botu Baslatiliyor...
echo ===================================================
cd /d "%~dp0"
if exist "venv\Scripts\streamlit.exe" (
    "venv\Scripts\streamlit.exe" run app.py
) else (
    echo Sanal ortam bulunamadi. Lutfen once kurulum adimlarini tamamlayin.
    pause
)
