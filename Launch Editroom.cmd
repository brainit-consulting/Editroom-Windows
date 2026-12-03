@echo off
cd /d "%~dp0"
for %%i in (python ffmpeg ffprobe ffplay) do (
 where %%i >nul 2>&1 || (echo Missing %%i. See README.md & pause & exit /b 1)
)
python editor.py
if errorlevel 1 pause
