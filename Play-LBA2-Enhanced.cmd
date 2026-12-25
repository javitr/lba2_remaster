@echo off
setlocal
cd /d "%~dp0"
set "profile=%~dp0player-enhanced"
if not exist "%profile%\" mkdir "%profile%"
if not exist "%profile%\" exit /b 1
if not exist "%profile%\lba2.cfg" (
    >"%profile%\lba2.cfg" echo TextureFilter: 2
    if errorlevel 1 exit /b 1
)
"lba2-classic-community\build\win64\lba2cc.exe" --game-dir "C:\Program Files (x86)\DotEmu\Little Big Adventure 2" --user-dir "%profile%" %*
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
