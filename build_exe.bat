@echo off
echo ========================================================
echo  RZ Creative & Media Studio — Building Standalone (.exe)
echo ========================================================
echo.

python -m pip install -r rz_creative_suite/requirements.txt
python -m PyInstaller --clean rz_creative_suite.spec

echo.
echo ========================================================
echo  Build complete! Output is located in: dist\RZ_Studio\RZ_Studio.exe
echo ========================================================
pause
