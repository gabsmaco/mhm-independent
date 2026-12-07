@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Execute instalar_windows.cmd primeiro.
  exit /b 1
)
if exist "ACEITE_WINDOWS.json" (
  echo Remova ou arquive ACEITE_WINDOWS.json antes de repetir o teste.
  exit /b 1
)
if exist "ACEITE_GUI_WINDOWS.json" exit /b 1
".venv\Scripts\python.exe" -m pip install "pyinstaller==6.11.1"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name MHM_Independente app.py
if errorlevel 1 exit /b 1
if not exist "dist\MHM_Independente\MHM_Independente.exe" exit /b 1
".venv\Scripts\python.exe" release_manifest.py create "dist\MHM_Independente"
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" release_manifest.py verify "dist\MHM_Independente"
if errorlevel 1 exit /b 1
start "" /wait "dist\MHM_Independente\MHM_Independente.exe" --self-test "%CD%\ACEITE_WINDOWS.json"
if errorlevel 1 exit /b 1
if not exist "ACEITE_WINDOWS.json" exit /b 1
start "" /wait "dist\MHM_Independente\MHM_Independente.exe" --gui-test "%CD%\ACEITE_GUI_WINDOWS.json"
if errorlevel 1 exit /b 1
if not exist "ACEITE_GUI_WINDOWS.json" exit /b 1
".venv\Scripts\python.exe" release_acceptance.py "dist\MHM_Independente" ACEITE_WINDOWS.json ACEITE_GUI_WINDOWS.json
if errorlevel 1 exit /b 1
echo Build criado em dist\MHM_Independente. Distribua a pasta inteira.
echo Teste manualmente em Windows antes de distribuir.
