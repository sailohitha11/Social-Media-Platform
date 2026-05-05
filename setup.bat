@echo off
echo ============================================
echo   Pulse - Mini Social Media Platform Setup
echo ============================================
echo.

echo [1/4] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: pip install failed. Make sure Python and pip are installed.
    pause
    exit /b 1
)

echo.
echo [2/4] Applying database migrations...
python manage.py migrate
if errorlevel 1 (
    echo ERROR: Migration failed.
    pause
    exit /b 1
)

echo.
echo [3/4] Creating media directories...
if not exist "media\avatars" mkdir media\avatars
if not exist "media\banners" mkdir media\banners
if not exist "media\posts" mkdir media\posts

echo.
echo [4/4] Setup complete!
echo.
echo ============================================
echo  To create a superuser (admin), run:
echo    python manage.py createsuperuser
echo.
echo  To start the server, run:
echo    python manage.py runserver
echo.
echo  Then open: http://127.0.0.1:8000
echo ============================================
pause
