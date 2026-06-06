@echo off
echo =========================================
echo [SCDM] Start updating geometry...
echo =========================================

start /wait "" "D:\Program Files\ANSYS Inc\v242\scdm\SpaceClaim.exe" /RunScript="%~dp0SCDM_Unbiased.py" /ExitAfterScript=True /Headless=True /Splash=False

if %ERRORLEVEL% NEQ 0 (
    echo [SCDM] Geometry Generation Failed! Error Code: %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)

echo [SCDM] Geometry updated successfully!
exit /b 0