@echo off
REM HRC Attendance System Setup Script for Windows

echo 🚀 Setting up HRC Attendance System...

REM Check if composer is installed
where composer >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Composer is not installed. Please install Composer first.
    pause
    exit /b 1
)

REM Check if npm is installed
where npm >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ NPM is not installed. Please install Node.js and NPM first.
    pause
    exit /b 1
)

REM Install PHP dependencies
echo 📦 Installing PHP dependencies...
composer install
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install PHP dependencies
    pause
    exit /b 1
)

REM Install Node.js dependencies
echo 📦 Installing Node.js dependencies...
npm install
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install Node.js dependencies
    pause
    exit /b 1
)

REM Copy environment file if it doesn't exist
if not exist .env (
    echo ⚙️ Creating environment file...
    copy .env.example .env
    echo ✅ .env file created. Please update database credentials.
) else (
    echo ℹ️ .env file already exists.
)

REM Generate application key
echo 🔑 Generating application key...
php artisan key:generate

REM Check if database connection works
echo 🔗 Testing database connection...
php artisan migrate:status >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ⚠️ Database connection failed. Please check your .env file and database settings.
    echo    Update the following in your .env file:
    echo    DB_CONNECTION=mysql
    echo    DB_HOST=127.0.0.1
    echo    DB_PORT=3306
    echo    DB_DATABASE=hrc_attendance
    echo    DB_USERNAME=your_username
    echo    DB_PASSWORD=your_password
    echo.
    echo    Then run: php artisan migrate ^&^& php artisan db:seed
    pause
    exit /b 1
)

REM Run migrations
echo 🗄️ Running database migrations...
php artisan migrate
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Migration failed
    pause
    exit /b 1
)

REM Seed the database
echo 🌱 Seeding database with initial data...
php artisan db:seed
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Database seeding failed
    pause
    exit /b 1
)

REM Build frontend assets
echo 🎨 Building frontend assets...
npm run build
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to build frontend assets
    pause
    exit /b 1
)

REM Create storage symlink
echo 🔗 Creating storage symlink...
php artisan storage:link

echo.
echo 🎉 Setup completed successfully!
echo.
echo 📋 Next steps:
echo    1. Start the development server: php artisan serve
echo    2. Visit: http://localhost:8000
echo    3. Login with:
echo       Email: admin@company.com
echo       Password: password123
echo.
echo 💡 For production deployment, remember to:
echo    - Set APP_ENV=production in .env
echo    - Set APP_DEBUG=false in .env
echo    - Configure your web server
echo    - Set proper file permissions
echo.
pause
