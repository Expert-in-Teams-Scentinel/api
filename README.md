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

**Rooms**
POST `/api/v{x}/rooms` - Create a room
GET `/api/v{x}/rooms` - List all rooms
GET `/api/v{x}/rooms/{id}` - Get room details

**Sensors**
POST `/api/v{x}/sensors` – Register a new sensor
GET `/api/v{x}/sensors` – List all sensors
GET `/api/v{x}/sensors/{id}` – Get sensor details

**Readings**
POST `/api/v2/readings` - Create a single reading (Supabase)
POST `/api/v2/readings/bulk` - Create multiple readings (Supabase)
POST `/api/v2/readings/training` - Create a single training reading (Postgres)
POST `/api/v2/readings/training/bulk` - Create multiple training readings (Postgres)
GET `/api/v{x}/readings?since=...&until=...&limit=100&offset=0&order=asc` - Query readings (paginated)
GET `/api/v{x}/readings/latest?sensor_id=1` - Get latest reading per sensor
GET `/api/v{x}/readings/averages?metric_name=temperature` - Get rolling averages

**ML**
GET `/api/v2/readings/{id}/predict` - Predict based on a reading's metrics

Example:

```bash
curl -X POST https://api.scentinel.site/api/v2/readings \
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
 ../core/          # Settings
```
