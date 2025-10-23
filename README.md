# Backend API

FastAPI backend for Scentinel

## Setup

Copy the environment file:

```bash
cp .env.example .env
docker compose up --detach --build
```

## Testing

```bash
python -m venv .venv
.venv\Scripts\activate  # source .venv/bin/activate (on Linux/Mac)
pip install -r requirements.txt
pytest
```

## API Usage

POST `/readings` - Create a single reading

```json
{
  "sensor_id": 1,
  "ts": "2025-10-23T19:00:00Z",
  "metrics": {
    "data1": 300,
    "data2": 650,
    "data3": 800,
    "data4": 1200,
    "data5": 950,
    "action": 1
  }
}
```

POST `/readings/bulk` - Create multiple readings

GET `/readings?since=2025-10-23T18:00:00Z&sensor_id=1` - Query readings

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
