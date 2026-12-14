# Installation

## Requirements

- Python 3.12
- Node.js 24
- MySQL
- Git
- Gemini API key (for AI features)

## 1. Clone the Repository

```bash
git clone https://github.com/Harsh0110v/projectflow.git
cd projectflow
```

## 2. Database Setup

Open MySQL as an administrator and run:

```sql
CREATE DATABASE projectflow_db;

CREATE USER 'projectflow_user'@'localhost'
IDENTIFIED BY 'your_password_here';

GRANT ALL PRIVILEGES ON projectflow_db.*
TO 'projectflow_user'@'localhost';
```

The project uses port 3307 by default in its environment
template. Change it to 3306 if required by your MySQL setup.

## 3. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Update the database credentials in `.env`.

Generate a JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated value into JWT_SECRET_KEY.

Add your Gemini API key to GEMINI_API_KEY.
A free-tier key can be used, subject to availability and limits.

Run the database migrations:

```powershell
python -m alembic upgrade head
```

Start the backend:

```powershell
python -m uvicorn app.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

## 4. Frontend Setup

Open another terminal from the project root.

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173 and register an account.

## 5. Testing

Backend:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests -q
```

Use a dedicated local development database for testing.

Frontend:

```powershell
cd frontend
npm run lint
npx vitest run
npm run build
```

AI connection test from the backend directory:

```powershell
.\.venv\Scripts\python.exe check_ai_connection.py
```

## Notes

- Never commit actual .env files.
- AI features require a valid Gemini API key.
- AI usage depends on provider availability and quota limits.
- The application is designed for local development.