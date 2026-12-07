@echo off
setlocal
cd /d "%~dp0"
py -3.12 offline_wheels.py verify wheelhouse
if errorlevel 1 exit /b 1
if exist .venv exit /b 1
py -3.12 -m venv .venv
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip --isolated install --no-index --no-cache-dir --only-binary=:all: --find-links wheelhouse -r requirements-offline.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -q
