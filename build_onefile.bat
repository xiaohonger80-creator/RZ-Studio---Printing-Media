@echo off
title RZ Creative & Media Studio - Build Single-File Portable EXE
echo ======================================================================
echo    Building Standalone Single-File (.exe): RZ_Studio_Portable.exe
echo    (Contains Python DLLs & all assets inside 1 file - safe for Telegram)
echo ======================================================================
echo.

cd /d "%~dp0"

echo [1/2] Verifying Python dependencies...
python -m pip install -r requirements.txt --quiet

echo.
echo [2/2] Compiling single-file executable with PyInstaller...
python -m PyInstaller --clean rz_creative_suite_onefile.spec

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ======================================================================
    echo  [SUCCESS] Single-file executable ready!
    echo  Location: dist\RZ_Studio_Portable.exe
    echo.
    echo  You can now send "RZ_Studio_Portable.exe" directly over Telegram,
    echo  Messenger, or USB drive without needing any other folders!
    echo ======================================================================
) else (
    echo.
    echo [ERROR] Build failed. Please review errors above.
)

pause
