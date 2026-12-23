@echo off
setlocal
cd /d "%~dp0"

set "VENV_PY=%~dp0..\zhkh_AI\.venv\Scripts\python.exe"
set "DEPS_DIR=%~dp0..\zhkh_AI\experiments\workplace_integration\.deps"

if not exist "%VENV_PY%" (
  echo [ERROR] Python venv not found: %VENV_PY%
  echo Please make sure ..\zhkh_AI\.venv exists before running RUN_TESTS.bat.
  exit /b 1
)

if not exist "%DEPS_DIR%" (
  echo [WARNING] Optional deps directory not found: %DEPS_DIR%
  echo Continuing with packages installed in %VENV_PY%.
) else (
  set "PYTHONPATH=%DEPS_DIR%"
)

"%VENV_PY%" -m unittest discover -s tests -v
