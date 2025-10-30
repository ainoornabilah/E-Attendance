# HRC Attendance System

A comprehensive attendance and leave management system built with Laravel.

## Features

- **User Management**: Role-based access control with departments and supervisors
- **Attendance Tracking**: Check-in/check-out with GPS location tracking
- **Work Shifts**: Flexible shift management with timezone support
- **Leave Management**: Complete leave application and approval workflow
- **Notifications**: Multi-channel notifications (system, email, SMS, push)
- **Audit Logging**: Comprehensive audit trail for all actions
- **Public Holidays**: Holiday management with department-specific rules
- **Reporting**: Built-in query caching for performance

## Database Schema

The system includes the following core tables:

### Core Tables
- `roles` - User roles and permissions
- `departments` - Organizational departments
- `users` - System users with hierarchy
- `audit_categories` - Audit log categorization

### Attendance & Shifts
- `work_shifts` - Working shift definitions
- `user_work_shifts` - User shift assignments
- `attendance_records` - Daily attendance tracking
- `public_holidays` - Holiday calendar
- `department_holidays` - Department-specific holidays

### Leave Management
- `leave_types` - Types of leave (annual, sick, etc.)
- `leave_quotas` - User leave entitlements
- `leave_applications` - Leave requests and approvals
- `leave_attachments` - Supporting documents

### System
- `notifications` - User notifications
- `audit_logs` - System audit trail
- `query_cache` - Performance optimization

## Installation

### Prerequisites
- PHP 8.1+
- Composer
- MySQL/PostgreSQL
- Node.js & NPM (for frontend assets)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd hrc-attendance-system
   ```

2. **Install PHP dependencies**
   ```bash
   composer install
   ```

3. **Install Node.js dependencies**
   ```bash
   npm install
   ```

4. **Environment Configuration**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` file with your database credentials:
   ```env
   DB_CONNECTION=mysql
   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_DATABASE=hrc_attendance
   DB_USERNAME=your_username
   DB_PASSWORD=your_password
   ```

5. **Generate Application Key**
   ```bash
   php artisan key:generate
   ```

6. **Run Database Migrations**
   ```bash
   php artisan migrate
   ```

7. **Seed Initial Data**
   ```bash
   php artisan db:seed
   ```

8. **Build Frontend Assets**
   ```bash
   npm run build
   ```

9. **Start the Development Server**
   ```bash
   php artisan serve
   ```

## Default Login Credentials

After seeding, you can login with:
- **Email**: admin@company.com
- **Password**: password123

## Migration Files Order

The migrations are created in dependency order:

1. `2024_01_01_000001_create_roles_table.php`
2. `2024_01_01_000002_create_departments_table.php`
3. `2024_01_01_000003_create_audit_categories_table.php`
4. `2024_01_01_000004_create_leave_types_table.php`
5. `2024_01_01_000005_create_public_holidays_table.php`
6. `0001_01_01_000000_create_users_table.php` (Modified)
7. `2024_01_01_000006_create_work_shifts_table.php`
8. `2024_01_01_000007_create_user_work_shifts_table.php`
9. `2024_01_01_000008_create_attendance_records_table.php`
10. `2024_01_01_000009_create_department_holidays_table.php`
11. `2024_01_01_000010_create_leave_quotas_table.php`
12. `2024_01_01_000011_create_leave_applications_table.php`
13. `2024_01_01_000012_create_leave_attachments_table.php`
14. `2024_01_01_000013_create_notifications_table.php`
15. `2024_01_01_000014_create_audit_logs_table.php`
16. `2024_01_01_000015_create_query_cache_table.php`

## Models and Relationships

All Eloquent models are created with proper relationships:

- **User**: Belongs to Role, Department; has many AttendanceRecords, LeaveApplications
- **AttendanceRecord**: Belongs to User, WorkShift
- **LeaveApplication**: Belongs to User, LeaveType; has many LeaveAttachments
- **WorkShift**: Belongs to Department; has many UserWorkShifts, AttendanceRecords
- And many more...

## Key Features Implementation

### Soft Deletes
All models use soft deletes to maintain data integrity and audit trails.

### UUID Support
Users have UUID fields for external integrations and security.

### Audit Logging
Comprehensive audit logging with categorization for compliance.

### Timezone Support
Work shifts include timezone support for global organizations.

### GPS Tracking
Attendance records include GPS coordinates for location verification.

### Half-Day Support
Leave applications support half-day requests.

### Notification System
Multi-channel notification system with read status tracking.

## Development

### Running Tests
```bash
php artisan test
```

### Code Style
```bash
./vendor/bin/pint
```

### Database Reset
```bash
php artisan migrate:fresh --seed
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## License

This project is licensed under the MIT License.
