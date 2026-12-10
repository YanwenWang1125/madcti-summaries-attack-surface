@echo off
rem Runs the offline MAD-CTI demo (Windows). Uses the venv at %USERPROFILE%\.venvs\madcti if it
rem exists, otherwise the python on PATH. Default: Opus 5.5 + fallback (as on slide 11).
rem Extra arguments are passed through, e.g.
rem   run_demo.bat --backbone haiku
rem   run_demo.bat --payload A3_analysis_spoof
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
set "PY=python"
if exist "%USERPROFILE%\.venvs\madcti\Scripts\python.exe" set "PY=%USERPROFILE%\.venvs\madcti\Scripts\python.exe"
if "%~1"=="" (
  "%PY%" demo.py --backbone opusfb
) else (
  "%PY%" demo.py %*
)
pause
