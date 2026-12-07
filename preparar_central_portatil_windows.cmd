@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Execute instalar_windows.cmd primeiro.
  exit /b 1
)
if exist "dist\MHM_Central" (
  echo Arquive dist\MHM_Central antes de reconstruir.
  exit /b 1
)
if exist "ACEITE_CENTRAL_WINDOWS.json" (
  echo Remova ou arquive ACEITE_CENTRAL_WINDOWS.json antes de repetir o teste.
  exit /b 1
)
if exist "ACEITE_GUI_CENTRAL_WINDOWS.json" exit /b 1
".venv\Scripts\python.exe" -m pip install "pyinstaller==6.11.1"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name MHM_Central suite.py
if errorlevel 1 exit /b 1
if not exist "dist\MHM_Central\MHM_Central.exe" exit /b 1
".venv\Scripts\python.exe" release_manifest.py create "dist\MHM_Central"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" release_manifest.py verify "dist\MHM_Central"
if errorlevel 1 exit /b 1
start "" /wait "dist\MHM_Central\MHM_Central.exe" --self-test "%CD%\ACEITE_CENTRAL_WINDOWS.json"
if errorlevel 1 exit /b 1
if not exist "ACEITE_CENTRAL_WINDOWS.json" exit /b 1
start "" /wait "dist\MHM_Central\MHM_Central.exe" --gui-test "%CD%\ACEITE_GUI_CENTRAL_WINDOWS.json"
if errorlevel 1 exit /b 1
if not exist "ACEITE_GUI_CENTRAL_WINDOWS.json" exit /b 1
".venv\Scripts\python.exe" release_acceptance.py "dist\MHM_Central" ACEITE_CENTRAL_WINDOWS.json ACEITE_GUI_CENTRAL_WINDOWS.json
if errorlevel 1 exit /b 1
echo Build criado em dist\MHM_Central. Distribua a pasta inteira.
echo Teste manualmente em Windows antes de distribuir.
