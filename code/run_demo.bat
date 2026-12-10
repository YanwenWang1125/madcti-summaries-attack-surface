@echo off
rem Runs the offline MAD-CTI demo with the venv at %USERPROFILE%\.venvs\madcti.
rem Default: Opus 5.5 + fallback (as on slide 11). Extra arguments are passed through, e.g.
rem   run_demo.bat --backbone haiku
rem   run_demo.bat --payload A3_analysis_spoof
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
if "%~1"=="" (
  "%USERPROFILE%\.venvs\madcti\Scripts\python.exe" demo.py --backbone opusfb
) else (
  "%USERPROFILE%\.venvs\madcti\Scripts\python.exe" demo.py %*
)
pause
