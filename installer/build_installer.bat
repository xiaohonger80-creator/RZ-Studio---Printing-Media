@echo off
title Build RZ Studio Setup Wizard
echo ======================================================================
echo   RZ Studio Setup Wizard Builder (PyInstaller + Inno Setup)
echo ======================================================================
echo.

cd /d "%~dp0.."

echo [1/2] Compiling Python Application with PyInstaller...
call build_exe.bat

echo.
echo [2/2] Checking for Inno Setup Compiler (ISCC.exe)...
set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"

if exist %ISCC% (
    echo Compiling Windows Setup Wizard (.exe)...
    %ISCC% installer\rz_studio_installer.iss
    echo.
    echo ======================================================================
    echo  Installer built successfully in: dist_installer\RZ_Studio_Setup_v2.1.0.exe
    echo ======================================================================
) else (
    echo [NOTE] Inno Setup 6 not found in standard paths.
    echo Standalone application folder is ready in: dist\RZ_Studio\
    echo To build a single-file Setup Wizard (.exe), install Inno Setup from:
    echo https://jrsoftware.org/isdl.php
)

pause
