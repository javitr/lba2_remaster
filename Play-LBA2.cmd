@echo off
setlocal
cd /d "%~dp0"
"lba2-classic-community\build\win64\lba2cc.exe" --game-dir "C:\Program Files (x86)\DotEmu\Little Big Adventure 2" --user-dir "%~dp0player" %*
if errorlevel 1 pause
