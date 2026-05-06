# 🚀 OmniResolve Backend - Quick Installation Guide

## Prerequisites
- **Python 3.11 or higher** ✅
- **PostgreSQL 14+** running (or Docker)
- **Redis 6+** running (or Docker)
- **Ollama** installed locally
- **pip** (Python package manager)

---

## Installation Steps

### **Step 1: Navigate to Backend Directory**
```bash
cd backend
```

### **Step 2: Create Virtual Environment**

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# If you get execution policy error:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux (Bash/Zsh):**
```bash
python -m venv .venv
source .venv/bin/activate
```

### **Step 3: Install Production Dependencies**
```bash
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed fastapi-0.115.0 uvicorn-0.30.0 sqlalchemy-2.0.0 ...
```

### **Step 4 (Optional): Install Development Dependencies**
For testing and development:
```bash
pip install -r requirements-dev.txt
```

### **Step 5: Verify Installation**
```bash
# Check FastAPI
python -c "import fastapi; print(f'FastAPI {fastapi.__version__} ✓')"

# Check SQLAlchemy
python -c "import sqlalchemy; print(f'SQLAlchemy {sqlalchemy.__version__} ✓')"

# Check Ollama client
python -c "import ollama; print('Ollama client ✓')"

# Check Celery
python -c "import celery; print(f'Celery {celery.__version__} ✓')"
```

---

## Installing Specific Packages

### **Just Web Server**
```bash
pip install fastapi uvicorn[standard]
```

### **Just Database**
```bash
pip install sqlalchemy alembic asyncpg psycopg2-binary pgvector
```

### **Just Cache & Tasks**
```bash
pip install redis celery[redis]
```

### **Just AI**
```bash
pip install ollama httpx tenacity
```

### **Just Testing**
```bash
pip install pytest pytest-asyncio pytest-cov
```

---

## Troubleshooting

### **"pip: command not found"**
```bash
python -m pip install -r requirements.txt
```

### **"No module named 'psycopg2'"**
Requires PostgreSQL development headers. Install:
- **Windows:** https://www.postgresql.org/download/windows/
- **macOS:** `brew install postgresql`
- **Linux:** `sudo apt-get install postgresql-dev`

### **"Failed building wheel for psycopg2-binary"**
```bash
# Use precompiled wheel
pip install psycopg2-binary
```

### **"HTTPConnectionPool ... Connection refused" (Redis)**
Ensure Redis is running:
```bash
# Docker
docker run -d -p 6379:6379 redis:latest

# Or using Redis CLI
redis-server
```

### **"ConnectionRefusedError" (PostgreSQL)**
Ensure PostgreSQL is running:
```bash
# Docker
docker run -d -p 5432:5432 postgres:14

# Windows: Start PostgreSQL service
# macOS: brew services start postgresql
```

---

## Dependency Breakdown

| Category | Purpose | Package |
|----------|---------|---------|
| **Web** | FastAPI server | fastapi, uvicorn |
| **Database** | PostgreSQL ORM | sqlalchemy, asyncpg, alembic |
| **Cache** | Redis cache & message queue | redis, celery |
| **AI** | Local Ollama LLM | ollama, httpx |
| **Auth** | JWT tokens & passwords | python-jose, passlib |
| **Validation** | Data validation | pydantic, email-validator |
| **Files** | Async file handling & data processing | aiofiles, pandas, openpyxl |
| **Voice** | Audio transcription | openai-whisper |
| **Logging** | Structured logging | structlog, rich |
| **Testing** | Unit & integration tests | pytest, pytest-asyncio |

---

## Freezing Current Dependencies

To create a locked version of dependencies (exact versions):
```bash
pip freeze > requirements.txt.lock
```

This ensures reproducible installations across environments.

---

## Updating Dependencies

```bash
# Update all packages
pip install --upgrade -r requirements.txt

# Update specific package
pip install --upgrade fastapi

# Check outdated packages
pip list --outdated
```

---

## Docker Alternative

If you prefer Docker to manage dependencies:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t omniresolve-backend .
docker run -p 8000:8000 omniresolve-backend
```

---

## Total Size

- **All dependencies:** ~500-800 MB (with cached wheels)
- **Installation time:** 2-5 minutes (depends on internet speed)

---

## Next Steps

After installation, run:

```bash
# Start the API server
uvicorn app.main:app --reload

# In another terminal, start Celery worker
celery -A app.tasks.celery_app worker --loglevel=info

# In another terminal, start Celery Beat scheduler
celery -A app.tasks.celery_app beat --loglevel=info
```

Access API docs: http://localhost:8000/docs

---

**Happy coding! 🚀**
