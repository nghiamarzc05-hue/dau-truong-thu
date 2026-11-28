@echo off
title Nong Trai Chien Thu - Beast Rancher
echo ====================================================
echo      DANG KHOI DONG NONG TRAI CHIEN THU...
echo ====================================================
cd /d "%~dp0"
"%LOCALAPPDATA%\Programs\Python\Python311\python.exe" main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Phat hien loi khi khoi dong bang duong dan rieng, dang thu bang python mac dinh...
    python main.py
    pause
)
