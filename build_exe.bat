@echo off
cd /d "%~dp0"
py -3 -m pip install --upgrade pyinstaller
py -3 -m PyInstaller --noconfirm --clean --windowed --name MediaConverter --onedir media_converter.py
echo.
echo Build finished. Copy ffmpeg.exe and ffprobe.exe into dist\MediaConverter\ffmpeg\
pause
