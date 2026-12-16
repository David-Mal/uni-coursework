@echo off
rem Lab 7 - runs every example and then the unit tests. Outputs go to out\
cd /d "%~dp0"
if not exist out mkdir out

echo === Requirement 1: seminar grammar S -^> x S y ^| epsilon ===
python main.py input\g_seminar.in input\seq_seminar_ok.in out\seminar_ok --trace
python main.py input\g_seminar.in input\seq_seminar_empty.in out\seminar_empty --trace
python main.py input\g_seminar.in input\seq_seminar_bad.in out\seminar_bad --trace
python main.py input\g_expr.in input\seq_expr.in out\expr --trace
python main.py input\g_not_ll1.in input\seq_seminar_ok.in out\not_ll1

echo.
echo === Requirement 2: BarcaScript grammar + PIF (from the Lab 5 scanner) ===
python main.py input\g_barca.in input\program1.pif out\program1
python main.py input\g_barca.in input\program2.pif out\program2
python main.py input\g_barca.in input\syntax_error1.pif out\syntax_error1
python main.py input\g_barca.in input\syntax_error2.pif out\syntax_error2
python main.py input\g_barca.in input\syntax_error3.pif out\syntax_error3

echo.
echo === Unit tests ===
python -m unittest tests -v

echo.
echo Results are also saved in the out folder.
pause
