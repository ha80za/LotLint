@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
    py -3 -m lotlint.gui
) else (
    python -m lotlint.gui
)
if errorlevel 1 (
    echo.
    echo LotLint requires Python 3.10+ with Tk. For Excel, install optional openpyxl.
    echo See README.md for setup instructions.
    pause
)
