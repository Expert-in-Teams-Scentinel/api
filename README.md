# Backend API

FastAPI backend for Scentinel

## Setup

```bash
cp .env.example .env
docker compose up --detach --build
```

## Testing (after setup)

```bash
docker compose run --rm -w /app fastapi pytest
```

## API Usage

All requests require: `X-API-KEY: your_api_key_here`

**Readings**
POST `/readings` - Create a single reading
POST `/readings/bulk` - Create multiple readings
GET `/readings?since=2025-10-23T18:00:00Z&sensor_id=1` - Query readings

**Sensors**
POST `/sensors` – Register a new sensor
GET `/sensors` – List all sensors
GET `/sensors/{sensor_id}` – Get sensor detail

Example:

```bash
curl -X POST https://api.scentinel.site/readings \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: your_api_key_here" \
  -d '{"sensor_id":1,"ts":"2025-10-23T19:00:00Z","metrics":{"data1":300,"data2":650,"data3":800,"data4":1200,"data5":950,"action":1}}'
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
