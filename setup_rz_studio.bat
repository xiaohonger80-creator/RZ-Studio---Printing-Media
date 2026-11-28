@echo off
setlocal EnableDelayedExpansion
title RZ Creative & Media Studio - Setup & Quick Launcher

echo ======================================================================
echo       RZ Creative & Media Studio (វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ) v2.1.0
echo       100%% Offline Prepress, Printing & Media Desktop Suite
echo ======================================================================
echo.

:: 1. Check Python installation
echo [1/4] Checking Python environment...
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not found in system PATH!
    echo Please download and install Python 3.10 - 3.13 from https://www.python.org/
    echo Make sure to check 'Add python.exe to PATH' during installation.
    pause
    exit /b 1
)
python --version

:: 2. Upgrade Pip & Install Dependencies
echo.
echo [2/4] Installing / Updating required packages (Optimized for Low & High PCs)...
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt --quiet
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Some packages failed to install. Retrying with verbose output...
    python -m pip install -r requirements.txt
)

:: 3. Create Windows Desktop Shortcut
echo.
echo [3/4] Creating Windows Desktop Shortcut...
set SCRIPT_DIR=%~dp0
set TARGET_PY=%SCRIPT_DIR%run.py
set ICON_PATH=%SCRIPT_DIR%rz_creative_suite\assets\branding\rz_logo.png
set SHORTCUT_NAME=RZ Creative & Media Studio.lnk
set DESKTOP_DIR=%USERPROFILE%\Desktop

powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%DESKTOP_DIR%\%SHORTCUT_NAME%'); $s.TargetPath = 'pythonw.exe'; $s.Arguments = '\"%TARGET_PY%\"'; $s.WorkingDirectory = '%SCRIPT_DIR%'; if (Test-Path '%ICON_PATH%') { $s.IconLocation = '%ICON_PATH%' }; $s.Save()"
if exist "%DESKTOP_DIR%\%SHORTCUT_NAME%" (
    echo [OK] Desktop shortcut created successfully: "%SHORTCUT_NAME%"
) else (
    echo [NOTE] Desktop shortcut skipped or created in user profile.
)

:: 4. Launch Application
echo.
echo [4/4] Starting RZ Creative & Media Studio...
echo Enjoy high-speed, offline-first printing and photo editing!
echo.
start "" python run.py
exit /b 0
