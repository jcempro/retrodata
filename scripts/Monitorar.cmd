@echo off
rem JeanCarloEM - https://github.com/jcempro/retrodata - RCF.md
rem MPL-2.0 https://www.mozilla.org/MPL/2.0/ - Sem garantia.
setlocal
title Retrodata - Monitor de arcade e midias
python -B -X utf8 "%~dp0automatizar.py" --observar --aplicar
if errorlevel 1 (
    echo O monitor parou. Confira a mensagem acima.
    pause
    exit /b 1
)
