# ⚡ OmniResolve Backend - Quick Start Cheat Sheet

## One-Command Install (Windows PowerShell)

```powershell
# Activate virtual environment + install all dependencies
.\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
```

## One-Command Install (macOS/Linux)

```bash
# Activate virtual environment + install all dependencies
source .venv/bin/activate && pip install -r requirements.txt
```

---

## Common Installation Commands

| Goal | Command |
|------|---------|
| **Install production only** | `pip install -r requirements.txt` |
| **Install prod + dev** | `pip install -r requirements.txt -r requirements-dev.txt` |
| **Install single package** | `pip install fastapi` |
| **Update all packages** | `pip install --upgrade -r requirements.txt` |
| **Freeze current state** | `pip freeze > requirements.txt.lock` |
| **List installed packages** | `pip list` |
| **Show package info** | `pip show fastapi` |
| **Remove package** | `pip uninstall fastapi` |

---

## Quick Package Verification

```bash
# Verify all critical packages are installed
python << 'EOF'
packages = ['fastapi', 'sqlalchemy', 'asyncpg', 'redis', 'celery', 'ollama', 'pydantic', 'pytest']
for pkg in packages:
    try:
        __import__(pkg)
        print(f"✅ {pkg}")
    except ImportError:
        print(f"❌ {pkg} - MISSING")
EOF
```

---

## Package Size Reference

| Package | Size | Purpose |
|---------|------|---------|
| `fastapi` | ~10 MB | Web framework |
| `sqlalchemy` | ~5 MB | ORM |
| `pandas` | ~50+ MB | Data processing |
| `openai-whisper` | ~100+ MB | Voice transcription |
| `ollama` | ~2 MB | LLM client |
| `celery` | ~5 MB | Task queue |
| `pytest` | ~10 MB | Testing |

**Total:** ~250-300 MB core + optional dependencies

---

## Service Dependencies (Must Be Running)

```bash
# PostgreSQL
docker run -d \
  -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=omniresolve \
  postgres:14

# Redis
docker run -d -p 6379:6379 redis:latest

# Ollama (Local LLM)
ollama serve  # in separate terminal
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

---

## Full Backend Startup (Windows)

```powershell
# Terminal 1: Activate venv
.\.venv\Scripts\Activate.ps1

# Terminal 2: Start API
uvicorn app.main:app --reload --port 8000

# Terminal 3: Start Celery Worker
celery -A app.tasks.celery_app worker --loglevel=info

# Terminal 4: Start Celery Beat
celery -A app.tasks.celery_app beat --loglevel=info
```

---

## Full Backend Startup (macOS/Linux)

```bash
# Terminal 1: Activate venv
source .venv/bin/activate

# Terminal 2: Start API
uvicorn app.main:app --reload --port 8000

# Terminal 3: Start Celery Worker
celery -A app.tasks.celery_app worker --loglevel=info

# Terminal 4: Start Celery Beat
celery -A app.tasks.celery_app beat --loglevel=info
```

---

## Access Points

| Component | URL | Purpose |
|-----------|-----|---------|
| **API** | http://localhost:8000 | FastAPI app |
| **Swagger Docs** | http://localhost:8000/docs | Interactive API docs |
| **ReDoc** | http://localhost:8000/redoc | Alternative API docs |
| **PostgreSQL** | localhost:5432 | Database |
| **Redis** | localhost:6379 | Cache/Queue |
| **Ollama** | localhost:11434 | LLM server |

---

## Troubleshooting Quick Links

| Issue | Solution |
|-------|----------|
| `No module named 'fastapi'` | `pip install fastapi` |
| `psycopg2 build failed` | `pip install psycopg2-binary` |
| `ConnectionRefusedError` | Ensure PostgreSQL/Redis running |
| `ModuleNotFoundError: 'celery'` | `pip install celery[redis]` |
| `Permission denied .venv/Scripts/Activate.ps1` | Run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |

---

## Environment File (.env)

Required in `backend/.env`:
```env
DEBUG=True
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/omniresolve
REDIS_URL=redis://localhost:6379/0
OLLAMA_BASE_URL=http://localhost:11434
```

---

## Pro Tips 💡

1. **Use `pip-tools`** for better dependency management:
   ```bash
   pip install pip-tools
   pip-compile requirements.in
   ```

2. **Keep venv clean**:
   ```bash
   pip cache purge  # Remove old package files
   ```

3. **Check for security vulnerabilities**:
   ```bash
   pip install safety
   safety check
   ```

4. **Upgrade pip itself**:
   ```bash
   python -m pip install --upgrade pip
   ```

5. **Create reproducible installs**:
   ```bash
   pip freeze > requirements.lock
   pip install -r requirements.lock
   ```

---

## File Structure

```
backend/
├── requirements.txt        ← Production dependencies
├── requirements-dev.txt    ← Development dependencies
├── INSTALLATION.md         ← Detailed installation guide
└── app/
    ├── main.py            ← FastAPI entry point
    ├── config.py          ← Configuration from .env
    ├── database.py        ← Database setup
    └── ...
```

---

## Next Steps

1. ✅ Run: `pip install -r requirements.txt`
2. ✅ Create: `backend/.env` with your settings
3. ✅ Run: `uvicorn app.main:app --reload`
4. ✅ Visit: http://localhost:8000/docs

**You're all set!** 🎉
