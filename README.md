# Backend API

FastAPI backend for Scentinel

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate  # source .venv/bin/activate (on Linux/Mac)
pip install -r requirements.txt
```

## Run

```bash
.venv\Scripts\activate  # source .venv/bin/activate (on Linux/Mac)
docker-compose up -d
cd src
uvicorn main:app --reload
```

## Testing

```bash
.venv\Scripts\activate  # source .venv/bin/activate (on Linux/Mac)
pytest
```

## Structure w. MVC Pattern

```txt
src/
 ../schemas/       # Pydantic request/response schemas
 ../controllers/   # API endpoints
 ../repositories/  # Database queries
 ../models/        # SQLAlchemy ORM models
 ../db/            # Database connection
 ../config/        # Settings
```
