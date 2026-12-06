@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PATCH_PYTHON=.venv\Scripts\python.exe"

if not exist "%PATCH_PYTHON%" (
    py -3.12 -m venv .venv || (
        python -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" && python -m venv .venv
    )
    if errorlevel 1 (
        echo Install Python 3.12, then run this file again.
        goto failed
    )
)

"%PATCH_PYTHON%" -c "import sys; from pathlib import Path; stamp = Path('.venv/installed-requirements.txt'); sys.exit(not stamp.is_file() or stamp.read_bytes() != Path('requirements.txt').read_bytes())"
if errorlevel 1 (
    "%PATCH_PYTHON%" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
    copy /y requirements.txt ".venv\installed-requirements.txt" >nul
)

"%PATCH_PYTHON%" patch.py
set "PATCH_STATUS=%ERRORLEVEL%"
pause
popd
exit /b %PATCH_STATUS%

:failed
pause
popd
exit /b 1
