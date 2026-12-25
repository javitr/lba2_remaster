@echo off
setlocal
cd /d "%~dp0"
set "LBA2_SOFT_SHADOW=1"
set "LBA2_SHADOW_TRACE="
set "LBA2_TEXFILTER=2"
"remaster-work\shadow-win64\lba2cc.exe" --game-dir "C:\Program Files (x86)\DotEmu\Little Big Adventure 2" --user-dir "%~dp0player-shadows" %*
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
