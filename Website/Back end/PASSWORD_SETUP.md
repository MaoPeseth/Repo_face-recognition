# Password Storage & User Management Setup

## Overview

The application now stores user credentials securely in PostgreSQL with:

- ✅ Password hashing (using werkzeug.security)
- ✅ Environment variables for database credentials
- ✅ User management CLI tool
- ✅ Secure session handling

## Setup Instructions

### 1. Environment Variables

- Copy `.env.example` to `.env`
- Update the `.env` file with your PostgreSQL credentials and a secure SECRET_KEY
- **IMPORTANT:** Never commit `.env` to version control (it's in `.gitignore`)

### 2. .env File Configuration

```
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=flaskdb
FLASK_ENV=development
SECRET_KEY=your-super-secret-key-change-this-in-production
```

### 3. Database Setup

When you run the app for the first time, it automatically:

- Creates the users table in PostgreSQL
- Initializes 3 default test users with hashed passwords

```bash
python app.py
```

### 4. Default Test Users

| Phone      | Password    | Role     |
| ---------- | ----------- | -------- |
| 0123456789 | lecturer123 | lecturer |
| 0987654321 | header123   | header   |
| 0555555555 | lecturer456 | lecturer |

## User Management

### Add a New User

```bash
python manage_users.py add 0123456789 mypassword lecturer "John Doe" john@example.com
```

### List All Users

```bash
python manage_users.py list
```

### Update User Password

```bash
python manage_users.py update 0123456789 newpassword
```

### Delete a User

```bash
python manage_users.py delete 0123456789
```

### Change Password (with verification)

```bash
python manage_users.py change-password 0123456789 oldpassword newpassword
```

## Security Features

### Password Hashing

- Passwords are hashed using **werkzeug.security.generate_password_hash**
- Uses PBKDF2 algorithm by default (can be configured)
- Passwords are **never** stored in plain text

### Session Security

- Login credentials are verified against hashed passwords in database
- Only user data (without password) is stored in session
- Secure session cookie handling

### Environment-Based Config

- Database password loaded from `.env` (not in source code)
- Secret key can be configured per environment
- Different credentials for dev/staging/production

## Database Schema

The `users` table contains:

- `id`: Primary key (auto-increment)
- `phoneNumber`: Unique phone number (indexed for fast lookup)
- `password_hash`: Hashed password (never plain text)
- `role`: User role (lecturer, header, etc.)
- `name`: User's full name
- `email`: User's email (unique)
- `created_at`: User creation timestamp

## Login Flow

1. Frontend sends phone number + password to `/api/login`
2. Backend queries database for user by phone number
3. Backend verifies password using `check_password()` (compares against hash)
4. If valid, user data (without password) is stored in session
5. Frontend receives success response and user data

## Production Best Practices

### Security

1. ✅ **Change SECRET_KEY** - Generate a strong random key for production
2. ✅ **Use strong passwords** - Enforce password complexity rules
3. ✅ **Use HTTPS** - Always use SSL/TLS in production
4. ✅ **Enable debug=False** - Disable debug mode in production
5. ✅ **Implement rate limiting** - Prevent brute force attacks
6. ✅ **Add logging** - Log authentication attempts

### Infrastructure

1. Use a secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.)
2. Keep database access restricted to application servers
3. Regular backups of the database
4. Keep PostgreSQL and Python packages updated

### Production Deployment






















































































































































































































































































































































































































































































































For production, consider:

- Using a secrets management service
- Setting environment variables directly in your hosting platform (Heroku, AWS, etc.)
- Using Python `keyring` library for additional security
- Implementing encryption for sensitive data

## Troubleshooting

### Users table not created

- Ensure PostgreSQL is running
- Check `.env` file has correct database credentials
- Check that the database exists

### Password verification fails

- Ensure password is correct (case-sensitive)
- Check the `password_hash` field in database is not NULL
- Try resetting password with `manage_users.py update`

### Database connection error

```
Error: could not translate host name "localhost" to address
```

- Ensure PostgreSQL is running
- Check DB_HOST in `.env` is correct
- Try connecting manually: `psql -U postgres -h localhost`
