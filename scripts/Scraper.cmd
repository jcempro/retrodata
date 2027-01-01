@echo off
rem JeanCarloEM - https://github.com/jcempro/retrodata - RCF.md
rem MPL-2.0 https://www.mozilla.org/MPL/2.0/ - Sem garantia.
setlocal
if "%~1"=="" (
    powershell.exe -NoProfile -File "%~dp0Scraper.ps1" --menu
) else (
    powershell.exe -NoProfile -File "%~dp0Scraper.ps1" %*
)
set "resultado=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %resultado%
