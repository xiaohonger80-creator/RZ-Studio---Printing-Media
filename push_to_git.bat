@echo off
setlocal EnableDelayedExpansion
title RZ Creative & Media Studio - Git Auto Push

echo ======================================================================
echo       RZ Creative & Media Studio — Push Updates to GitHub
echo       Repository: xiaohonger80-creator/RZ-Studio---Printing-Media
echo ======================================================================
echo.

:: 1. Locate Git executable
set GIT_CMD=git
where git >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    if exist "C:\Users\KOLDER\AppData\Local\Programs\Git\cmd\git.exe" (
        set GIT_CMD="C:\Users\KOLDER\AppData\Local\Programs\Git\cmd\git.exe"
    ) else if exist "%LOCALAPPDATA%\Programs\Git\cmd\git.exe" (
        set GIT_CMD="%LOCALAPPDATA%\Programs\Git\cmd\git.exe"
    ) else if exist "C:\Program Files\Git\cmd\git.exe" (
        set GIT_CMD="C:\Program Files\Git\cmd\git.exe"
    ) else (
        echo [ERROR] Git was not found on this system!
        echo Please ensure Git is installed.
        pause
        exit /b 1
    )
)

cd /d "%~dp0"

:: 2. Display current repository status
echo [1/4] Checking Git repository status...
%GIT_CMD% status --short
echo.

:: 3. Prompt for commit message
set /p COMMIT_MSG="Enter commit message (Press Enter for default: 'update RZ Studio'): "
if "%COMMIT_MSG%"=="" (
    set COMMIT_MSG=update RZ Studio - %DATE% %TIME%
)

:: 4. Stage all changes
echo.
echo [2/4] Staging all modified and new files...
%GIT_CMD% add .
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Failed to stage files.
    pause
    exit /b %ERRORLEVEL%
)

:: 5. Commit changes
echo.
echo [3/4] Committing with message: "%COMMIT_MSG%"
%GIT_CMD% commit -m "%COMMIT_MSG%"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [NOTE] No new changes to commit or commit was skipped.
)

:: 6. Push to GitHub
echo.
echo [4/4] Pushing changes to GitHub (origin/main)...
%GIT_CMD% push origin main
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ======================================================================
    echo  [SUCCESS] All changes successfully pushed to GitHub!
    echo  Link: https://github.com/xiaohonger80-creator/RZ-Studio---Printing-Media
    echo ======================================================================
) else (
    echo.
    echo ======================================================================
    echo  [ERROR] Push failed. Please check your internet connection or
    echo  GitHub credentials.
    echo ======================================================================
)

echo.
pause
