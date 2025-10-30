#!/bin/bash

# HRC Attendance System Setup Script

echo "🚀 Setting up HRC Attendance System..."

# Check if composer is installed
if ! command -v composer &> /dev/null; then
    echo "❌ Composer is not installed. Please install Composer first."
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ NPM is not installed. Please install Node.js and NPM first."
    exit 1
fi

# Install PHP dependencies
echo "📦 Installing PHP dependencies..."
composer install

if [ $? -ne 0 ]; then
    echo "❌ Failed to install PHP dependencies"
    exit 1
fi

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
npm install

if [ $? -ne 0 ]; then
    echo "❌ Failed to install Node.js dependencies"
    exit 1
fi

# Copy environment file if it doesn't exist
if [ ! -f .env ]; then
    echo "⚙️ Creating environment file..."
    cp .env.example .env
    echo "✅ .env file created. Please update database credentials."
else
    echo "ℹ️ .env file already exists."
fi

# Generate application key
echo "🔑 Generating application key..."
php artisan key:generate

# Check if database connection works
echo "🔗 Testing database connection..."
php artisan migrate:status > /dev/null 2>&1

if [ $? -ne 0 ]; then
    echo "⚠️ Database connection failed. Please check your .env file and database settings."
    echo "   Update the following in your .env file:"
    echo "   DB_CONNECTION=mysql"
    echo "   DB_HOST=127.0.0.1"
    echo "   DB_PORT=3306"
    echo "   DB_DATABASE=hrc_attendance"
    echo "   DB_USERNAME=your_username"
    echo "   DB_PASSWORD=your_password"
    echo ""
    echo "   Then run: php artisan migrate && php artisan db:seed"
    exit 1
fi

# Run migrations
echo "🗄️ Running database migrations..."
php artisan migrate

if [ $? -ne 0 ]; then
    echo "❌ Migration failed"
    exit 1
fi

# Seed the database
echo "🌱 Seeding database with initial data..."
php artisan db:seed

if [ $? -ne 0 ]; then
    echo "❌ Database seeding failed"
    exit 1
fi

# Build frontend assets
echo "🎨 Building frontend assets..."
npm run build

if [ $? -ne 0 ]; then
    echo "❌ Failed to build frontend assets"
    exit 1
fi

# Create storage symlink
echo "🔗 Creating storage symlink..."
php artisan storage:link

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "   1. Start the development server: php artisan serve"
echo "   2. Visit: http://localhost:8000"
echo "   3. Login with:"
echo "      Email: admin@company.com"
echo "      Password: password123"
echo ""
echo "💡 For production deployment, remember to:"
echo "   - Set APP_ENV=production in .env"
echo "   - Set APP_DEBUG=false in .env"
echo "   - Configure your web server"
echo "   - Set proper file permissions"
echo ""
