"""
Database Initialization Module
Handles database creation, schema setup, and seeding
"""

from .models import db, User


def init_database(app):
    """
    Initialize the database with all tables and default data.
    
    Args:
        app: Flask application instance
    """
    with app.app_context():
        # Create all tables from model definitions
        db.create_all()
        print("✓ Database tables created/verified")

        # Seed default users if database is empty
        if User.query.first() is None:
            seed_default_users()
            print("✓ Default users created in PostgreSQL database")
        else:
            print("✓ Database already has users, skipping seed")


def seed_default_users():
    """Seed the database with default users"""
    default_users = [
        {
            "phoneNumber": "0123456789",
            "password": "lecturer123",
            "role": "lecturer",
            "name": "Ratha",
            "email": "ratha@example.com",
        },
        {
            "phoneNumber": "0987654321",
            "password": "header123",
            "role": "header",
            "name": "Jane Smith",
            "email": "jane@example.com",
        },
        {
            "phoneNumber": "0555555555",
            "password": "lecturer456",
            "role": "lecturer",
            "name": "Mike Johnson",
            "email": "mike@example.com",
        },
    ]

    for user_data in default_users:
        user = User(
            phoneNumber=user_data["phoneNumber"],
            role=user_data["role"],
            name=user_data["name"],
            email=user_data["email"],
        )
        user.set_password(user_data["password"])
        db.session.add(user)

    db.session.commit()


def find_user(phone, password):
    """
    Find user by phone number and verify password.
    
    Args:
        phone: User's phone number
        password: User's password (plain text)
        
    Returns:
        User dictionary if found and password is correct, None otherwise
    """
    user = User.query.filter_by(phoneNumber=phone).first()
    if user and user.check_password(password):
        return user.to_dict()
    return None
