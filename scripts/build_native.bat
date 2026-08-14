@echo off
REM Configures and builds the native recovery_engine pybind11 module,
REM then verifies it can be imported from python\.
setlocal

cd /d "%~dp0.."

where cmake >nul 2>nul
if errorlevel 1 (
    echo ERROR: cmake was not found on PATH. Install CMake 3.18+ and try again.
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv not found. Run:
    echo   python -m venv .venv
    echo   .venv\Scripts\activate
    echo   pip install -r requirements.txt
    exit /b 1
)

echo Installing pybind11 into the venv if missing...
".venv\Scripts\python.exe" -m pip install pybind11 --quiet

echo Configuring CMake...
cmake -S . -B build -DPython_EXECUTABLE="%CD%\.venv\Scripts\python.exe"
if errorlevel 1 (
    echo ERROR: CMake configure failed.
    exit /b 1
)

echo Building Release...
cmake --build build --config Release
if errorlevel 1 (
    echo ERROR: Build failed.
    exit /b 1
)

echo.
echo Looking for the built module in python\...
dir /b python\recovery_engine*.pyd 2>nul
if errorlevel 1 (
    echo WARNING: recovery_engine*.pyd not found directly in python\.
    echo Check build\native\Release\ and copy it manually if needed.
)

echo.
echo Verifying import...
cd python
"..\.venv\Scripts\python.exe" -c "import recovery_engine; print('OK — recovery_engine imported. ScanMode.Raw =', recovery_engine.ScanMode.Raw)"

endlocal
