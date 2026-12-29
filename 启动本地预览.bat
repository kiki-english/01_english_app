@echo off
chcp 65001 >nul
cd /d "%~dp0"
netstat -ano | findstr ":8080 " | findstr "LISTENING" >nul
if %errorlevel%==0 (
    start "" http://127.0.0.1:8080/
    exit /b 0
)
echo ====================================================
echo   English App Server (PC + iPhone on same Wi-Fi)
echo ====================================================
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /C:"IPv4"') do (
    for /f "tokens=* delims= " %%b in ("%%a") do echo   iPhone URL: http://%%b:8080/
)
echo   PC URL:     http://127.0.0.1:8080/
echo   Close this window to stop the server.
echo ====================================================
start "" /b cmd /c "timeout /t 1 /nobreak >nul & start "" http://127.0.0.1:8080/"
python -m http.server 8080 --bind 0.0.0.0
pause