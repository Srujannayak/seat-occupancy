@echo off
echo Copying Seat Occupancy System to your Documents folder...
echo.

set "SOURCE=%~dp0"
set "DEST=%USERPROFILE%\Documents\Seat Occupancy"

robocopy "%SOURCE%." "%DEST%" /E /XD "venv" "node_modules" "runs" "__pycache__" "training_data" ".git" "training" "logs" /XF "temp_*.mp4" "occupancy.db" "copy_to_documents.bat"

echo.
echo =======================================================
echo COPY COMPLETE!
echo Your project is now located at: %DEST%
echo =======================================================
pause
