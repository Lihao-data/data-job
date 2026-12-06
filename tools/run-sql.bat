@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0.."

set "MYSQL=D:\Develop\mysql-8.0.44-winx64\bin\mysql.exe"

if "%~1"=="" (
  echo Usage: tools\run-sql.bat projects\project2-orders\sql\01-ods-load.sql
  popd
  pause
  exit /b 1
)

if not exist "%~1" (
  echo [ERROR] file not found: %~1
  popd
  pause
  exit /b 1
)

echo Running %~1 ...
"%MYSQL%" -uroot --local-infile=1 --default-character-set=utf8mb4 practice < "%~1"
set "CODE=%errorlevel%"
echo.
echo [exit code = %CODE%]

popd
pause
