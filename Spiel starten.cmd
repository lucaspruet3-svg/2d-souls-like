@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=py -3"
%PYTHON% --version >nul 2>&1
if errorlevel 1 set "PYTHON=python"

%PYTHON% -c "import sys; raise SystemExit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 goto :python_missing

%PYTHON% -c "import pygame, PIL" >nul 2>&1
if errorlevel 1 (
    echo Installiere die benoetigten Spielpakete ...
    %PYTHON% -m pip install -r requirements.txt
    if errorlevel 1 goto :install_failed
)

%PYTHON% spiel_es_einfach.py
if errorlevel 1 goto :start_failed
exit /b 0

:python_missing
echo Python 3.11 oder neuer wurde nicht gefunden. Bitte Python installieren und erneut starten.
pause
exit /b 1

:install_failed
echo Die Pakete konnten nicht installiert werden. Pruefe deine Internetverbindung oder nutze das VS-Code-Terminal.
pause
exit /b 1

:start_failed
echo Das Spiel wurde mit einem Fehler beendet. Die Meldung steht oben im Fenster.
pause
exit /b 1
