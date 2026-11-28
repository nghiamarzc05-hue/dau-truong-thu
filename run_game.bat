@echo off
title Nong Trai Chien Thu - Beast Farm & Arena
echo ====================================================
echo      DANG KHOI DONG NONG TRAI CHIEN THU...
echo ====================================================
cd /d "%~dp0"
setlocal

rem --- Tim Python: py launcher -> python trong PATH -> ban cai mac dinh ---
set "PY_CMD="
py -3 --version >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD python --version >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD (
    for %%V in (313 312 311 310 39) do (
        if not defined PY_CMD if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PY_CMD="%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe""
    )
)
if not defined PY_CMD (
    echo.
    echo [LOI] Khong tim thay Python tren may nay.
    echo Hay cai Python 3.10 tro len tu https://www.python.org/downloads/
    echo Nho tick o "Add python.exe to PATH" khi cai dat, roi chay lai file nay.
    echo.
    pause
    exit /b 1
)

rem --- Kiem tra thu vien, thieu thi tu cai ---
%PY_CMD% -c "import pygame, PIL" >nul 2>&1
if errorlevel 1 (
    echo Dang cai thu vien con thieu ^(pygame, Pillow^)...
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [LOI] Cai thu vien that bai. Kiem tra mang roi chay lai file nay.
        pause
        exit /b 1
    )
)

%PY_CMD% main.py
if errorlevel 1 (
    echo.
    echo Game da thoat voi loi. Xem thong bao loi o tren.
    pause
)
endlocal
