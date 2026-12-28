@echo off
setlocal
cd /d "%~dp0"

where wsl >nul 2>&1
if errorlevel 1 (
    echo [!] WSL is not installed on this Windows PC.
    echo     Install WSL2 once in an elevated PowerShell:
    echo       wsl --install
    echo     Then reboot and run start_windows.bat again.
    pause
    exit /b 1
)

wsl -e bash -c "test -x \"$HOME/.midx_runtime/qemu/usr/bin/qemu-aarch64\"" >nul 2>&1
if errorlevel 1 (
    echo [*] First-time setup: extracting bundled ARM64 runtime in WSL...
    wsl -e bash setup_runtime.sh
    if errorlevel 1 (
        echo [!] setup_runtime.sh failed.
        pause
        exit /b 1
    )
)

wsl -e bash start_vps.sh %*
