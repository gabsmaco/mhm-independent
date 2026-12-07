@echo off
setlocal
cd /d "%~dp0"
if exist wheelhouse exit /b 1
mkdir wheelhouse || exit /b 1
py -3.12 -m pip download --only-binary=:all: --dest wheelhouse -r requirements-offline.txt
if errorlevel 1 exit /b 1
py -3.12 offline_wheels.py create wheelhouse
if errorlevel 1 exit /b 1
py -3.12 offline_wheels.py verify wheelhouse
