import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
DB_USER="postgres"
DB_PASSWORD="Seth123"
DB_HOST="localhost"
DB_PORT=5432
DB_NAME="flaskdb"
FLASK_ENV="development"
SECRET_KEY="your-super-secret-key-change-this-in-production"

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "flaskdb")

# Build the database URI
SQLALCHEMY_DATABASE_URI = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
SQLALCHEMY_TRACK_MODIFICATIONS = False