@echo off
rem Lab 8: compile the C parser, validate it, compare it with yacc (about 1-2 minutes).
rem gcc, bison and flex come from MSYS2; change the path if it is installed elsewhere.
cd /d "%~dp0"
set PATH=C:\msys64\ucrt64\bin;C:\msys64\usr\bin;%PATH%
gcc -std=c11 -Wall -Wextra -O2 -o parser.exe parser.c
echo === Example: x x x y y y with the seminar grammar ===
.\parser.exe ..\LAB7\input\g_seminar.in ..\LAB7\input\seq_seminar_ok.in
echo === Requirement 2: validation ===
python validate.py
echo === Requirement 3: comparison with yacc ===
python compare.py
pause
