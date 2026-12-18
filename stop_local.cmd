@echo off
cd /d "%~dp0"
call scripts\stop_demo.cmd
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqladmin.exe" --defaults-file="D:\deepseekai\dain\support-mysql\admin.cnf" shutdown
if errorlevel 1 pause
