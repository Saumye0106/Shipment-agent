@echo off
echo Shipment Agent 3.2
echo ==================
echo Starting server...
echo Open http://127.0.0.1:8000 in your browser.
echo Press Ctrl+C to stop.
echo.
py -m backend.server
if errorlevel 1 (
    echo.
    echo Error: could not start the server.
    echo Make sure Python 3.10 or later is installed and on your PATH.
    echo Try: py --version
    pause
)
