@echo off
rem JeanCarloEM https://github.com/jcempro/retrodata RCF.md
rem MPL-2.0 https://www.mozilla.org/MPL/2.0/ Sem garantia.
setlocal
set "PYTHON=python"
if exist "%~dp0..\.retrodata-local\scrapy-env\Scripts\python.exe" set "PYTHON=%~dp0..\.retrodata-local\scrapy-env\Scripts\python.exe"
"%PYTHON%" -B -X utf8 "%~dp0diagnostico.py" %*
set "RC=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RC%
