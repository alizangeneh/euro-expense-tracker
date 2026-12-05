@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul || (echo Install Python 3.12 from python.org first. & exit /b 1)
py -m pip install -r requirements-build.txt || exit /b 1
py scripts\build_release.py || exit /b 1
echo Build complete. See dist and release directories.
echo Keep your expenses.csv next to your new EXE. Never overwrite your existing CSV.
