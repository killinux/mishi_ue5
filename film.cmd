@echo off
rem A multi-angle film of one action: asks which outfit and which action (Tools\film.py; options there).
rem   film.cmd                  asks
rem   film.cmd g05_s01          that outfit's ultimate
rem   film.cmd a06_s01 skill1 --preview
chcp 65001 >nul
python "%~dp0Tools\film.py" %*
echo.
pause
