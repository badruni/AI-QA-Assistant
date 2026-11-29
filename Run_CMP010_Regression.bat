@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%~dp0.venv-scanner\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo ERROR: Python scanner tidak ditemukan:
  echo %PYTHON%
  echo Pastikan file BAT berada di folder utama AI-QA-Assistant.
  pause
  exit /b 2
)
"%PYTHON%" "%~dp0CMP010_Regression_Test.py"
set "RESULT=%ERRORLEVEL%"
echo.
if "%RESULT%"=="0" (
  echo CMP010 REGRESSION: ALL TESTS PASSED
) else (
  echo CMP010 REGRESSION: CHECK FAILED TESTS ABOVE
)
pause
exit /b %RESULT%
