@echo off
REM Start automatic invoice monitoring in continuous mode

echo ========================================
echo  Invoice OCR - Automatic Monitoring
echo ========================================
echo.

REM Check virtual environment
if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found!
    echo Run installation first.
    pause
    exit /b 1
)

REM Activate environment
call .venv\Scripts\activate.bat

echo [INFO] Watcher started - monitoring input\ folder
echo [INFO] Logs saved in: watcher.log
echo [INFO] CSV output: output\csv\invoices.csv
echo.
echo Drop invoices to input\ folder - they will be automatically processed
echo.
echo To stop, press Ctrl+C
echo ========================================
echo.

REM Start watcher
python watcher.py --input ./input --out ./output/csv/invoices.csv

pause
