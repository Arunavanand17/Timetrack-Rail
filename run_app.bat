@echo off
title TimeTrack Rail — Local Server
echo ========================================================
echo   TimeTrack Rail - India's Intelligent Railway Companion
echo   One Platform. Every Railway Journey.
echo ========================================================
echo.
echo Starting server on http://127.0.0.1:5002 ...
start "" "http://127.0.0.1:5002"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" app.py
) else (
    where py >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        py app.py
    ) else (
        python app.py
    )
)
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Server exited with an error. Check that requirements are installed.
    pause
)
