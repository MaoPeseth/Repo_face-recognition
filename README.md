# Face Recognition Attendance System

## Overview

Student attendance tracking system using facial recognition technology.

## Tech Stack

- **Backend**: Flask, PostgreSQL, Redis
- **Frontend**: HTML, CSS, JavaScript
- **Face Recognition**: InsightFace
- **Deployment**: Docker, Docker Compose

## Directory Structure

```
backend/          - Flask API server
frontend/         - Web interface
tests/            - Test suites
docs/             - Documentation
```

## Quick Start

### Prerequisites

- Python 3.10+
- Docker & Docker Compose
- PostgreSQL 15
- Redis 7

### Setup

1. **Clone and navigate to project**

```bash
cd Face_recogniton/website
```

2. **Create .env file**

```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Using Docker Compose (Recommended)**

```bash
docker-compose up -d
```

4. **Or Local Setup**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
export FLASK_APP=backend/app.py
flask run
```

## API Endpoints

### Health Check

- `GET /api/health` - Check API status

### Authentication (to be implemented)

- `POST /api/auth/register` - Register new account
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout

### Face Recognition (to be implemented)

- `POST /api/recognition/register` - Register face
- `POST /api/recognition/recognize` - Recognize face

### Attendance (to be implemented)

- `GET /api/attendance` - Get attendance records
- `POST /api/attendance` - Record attendance

## Project Structure Details

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture.

## Development

### Running Tests

```bash
pytest tests/
```

### Code Style

```bash
black backend/
flake8 backend/
```

### Database Migrations

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

## Documentation

- [Setup Guide](docs/SETUP.md)
- [API Documentation](docs/API.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [IP Camera Setup](docs/CAMERA_SETUP.md)

## License

MIT

## Contact

For support, contact the development team.
