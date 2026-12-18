@echo off
cd /d "%~dp0"
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" --no-defaults --default-character-set=utf8mb4 -h 127.0.0.1 -P 13306 -u support_app -p ecommerce_support
if errorlevel 1 pause
