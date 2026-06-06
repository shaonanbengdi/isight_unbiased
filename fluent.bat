@echo off
echo =========================================
echo [Fluent] Starting meshing and solving...
echo =========================================

:: 1. Set Ansys environment variables
set AWP_ROOT242=d:\Program Files\ANSYS Inc242\v242
set PATH=%AWP_ROOT242%\fluent\ntbin\win64;%PATH%

:: 2. Switch to batch file directory
cd /d "%~dp0"

:: 3. Run Fluent.py script
"D:\py\Anaconda3\envs\pyfluent_env\python.exe" "%~dp0Fluent.py"

if %ERRORLEVEL% NEQ 0 (
    echo [Fluent] Solver failed! Error code: %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)

echo [Fluent] Solver finished!
echo [Cleanup] Archiving .trn logs to trn folder...
if not exist "%~dp0trn" mkdir "%~dp0trn"
move /y "%~dp0*.trn" "%~dp0trn\" >nul 2>nul
echo [Cleanup] Log archiving completed!
exit /b 0
