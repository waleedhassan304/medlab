@echo off
REM ============================================================================
REM MedLab LIMS Desktop Executable & Installer Automated Build Script
REM Builds Vite React Web Client, Electron Executable and Inno Setup Installer
REM ============================================================================

echo ============================================================================
echo ==> STEP 1: Building Frontend Assets with Vite...
echo ============================================================================
cd frontend
call npm install
call npm run build

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Frontend build failed.
    exit /b %ERRORLEVEL%
)

echo ============================================================================
echo ==> STEP 2: Building Electron Desktop Executable Bundle...
echo ============================================================================
call npm run electron:build

if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Electron packaging failed.
    exit /b %ERRORLEVEL%
)

echo ============================================================================
echo ==> STEP 3: Compiling Standalone Inno Setup Windows Installer (.exe)...
echo ============================================================================
cd ..
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\medlab-setup.iss
    echo [SUCCESS] Windows Installer created at: dist-installer\MedLab-LIMS-Setup-v1.0.exe
) else (
    echo [NOTE] Inno Setup compiler (ISCC.exe) not found in Program Files.
    echo [NOTE] electron-builder NSIS standalone executable is available in frontend\dist-electron\
)

echo ============================================================================
echo ==> BUILD COMPLETE! Desktop installer files ready in dist-electron and dist-installer
echo ============================================================================

