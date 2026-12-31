@echo off
cd /d "%~dp0"
py -3 media_converter.py
if errorlevel 1 pause
