@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.12 x64 com Tkinter e Python Launcher.
  pause
  exit /b 1
)
py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install --require-hashes -r requirements-lock.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest discover -q
if errorlevel 1 goto fail
echo Instalacao concluida. Execute iniciar_windows.cmd.
pause
exit /b 0
:fail
echo Falha na instalacao ou nos testes. Consulte as mensagens acima.
pause
exit /b 1
