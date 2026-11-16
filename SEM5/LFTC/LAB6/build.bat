@echo off
rem Build + run all tests on Windows (flex/bison from MSYS2, gcc from UCRT64).
rem Adjust MSYS if MSYS2 is installed elsewhere.
set MSYS=C:\msys64
set PATH=%MSYS%\ucrt64\bin;%MSYS%\usr\bin;%PATH%
cd /d "%~dp0"
if not exist out mkdir out
mingw32-make test
