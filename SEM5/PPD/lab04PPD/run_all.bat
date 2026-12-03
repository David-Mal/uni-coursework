@echo off
REM Runs the whole experiment on Windows 10 (JDK and Python must be on PATH)
cd /d "%~dp0"
python tools\benchmark.py || exit /b 1
python tools\summarize.py
