
@echo off
title RZ Creative & Media Studio - Build Standalone Suite
echo ======================================================================
echo       RZ Creative & Media Studio — Building Standalone (.exe)
echo ======================================================================
echo.

cd /d "%~dp0"

echo [1/3] Verifying Python dependencies...
python -m pip install -r requirements.txt --quiet

echo.
echo [2/3] Compiling with PyInstaller...
python -m PyInstaller --clean rz_creative_suite.spec
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] PyInstaller compilation failed!
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo [3/3] Packaging into zip archive for safe Telegram/cloud sharing...
powershell -NoProfile -Command "if (Test-Path 'dist\RZ_Studio') { Compress-Archive -Path 'dist\RZ_Studio\*' -DestinationPath 'dist\RZ_Studio_v2.1.0_Windows.zip' -Force; Write-Host '[OK] Created dist\RZ_Studio_v2.1.0_Windows.zip' }"

echo.
echo ======================================================================
echo  [BUILD COMPLETE]
echo  1. Folder Distribution:  dist\RZ_Studio\RZ_Studio.exe
echo  2. Telegram Share Zip:   dist\RZ_Studio_v2.1.0_Windows.zip
echo.
echo  [CRITICAL NOTE FOR TELEGRAM / MESSENGER SHARING]:
echo  - DO NOT send just "RZ_Studio.exe" alone!
echo    (Otherwise receiver gets: 'Failed to load Python DLL _internal\python313.dll')
echo  - ALWAYS send the entire "RZ_Studio_v2.1.0_Windows.zip" file.
echo    The receiver must Right-Click -> "Extract All..." before running!
echo.
echo  - OR build a 1-file standalone exe by running: build_onefile.bat
echo ======================================================================
echo.
pause
