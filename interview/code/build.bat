@echo off
set "MSVC=D:\Develop\VS2026\VC\Tools\MSVC\14.52.37025"
set "SDK=C:\Program Files (x86)\Windows Kits\10"

set "INCLUDE=%MSVC%\include;%SDK%\Include\10.0.26100.0\ucrt;%SDK%\Include\10.0.26100.0\um;%SDK%\Include\10.0.26100.0\shared"
set "LIB=%MSVC%\lib\x64;%SDK%\Lib\10.0.26100.0\ucrt\x64;%SDK%\Lib\10.0.26100.0\um\x64"
set "PATH=%MSVC%\bin\Hostx64\x64;%PATH%"

cd /d "D:\Develop\data-job\interview\code"
cl /EHsc /utf-8 /nologo all.cpp
if errorlevel 1 exit /b 1
all.exe
