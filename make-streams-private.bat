@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Python is not installed. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH". & pause & exit /b 1)
title Make private YouTube streams (for testing)
python -c "import googleapiclient, google_auth_oauthlib" 2>nul || python -m pip install --quiet google-api-python-client google-auth-oauthlib
python make_streams.py
pause
