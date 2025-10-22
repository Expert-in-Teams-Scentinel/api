def test_ingest_reading(client, sample_enose_sensor):
    """Test ingesting a single reading."""
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {
            "tvoc_ppb": 300,
            "eco2_ppm": 650,
            "h2s_ppb": 8,
            "nh3_ppb": 12,
            "temp_c": 22.5,
            "rh_pct": 45.0,
        },
    }

    response = client.post("/readings", json=reading_data)

    assert response.status_code == 201
    data = response.json()
    assert data["sensor_id"] == reading_data["sensor_id"]
    assert data["ts"] == reading_data["ts"]
    assert data["metrics"] == reading_data["metrics"]
    assert "id" in data


def test_ingest_bulk_readings(client, sample_enose_sensor):
    """Test ingesting multiple readings at once."""
    bulk_data = {
        "readings": [
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:00:00Z",
                "metrics": {"tvoc_ppb": 300, "eco2_ppm": 650},
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:01:00Z",
                "metrics": {"tvoc_ppb": 320, "eco2_ppm": 670},
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:02:00Z",
                "metrics": {"tvoc_ppb": 310, "eco2_ppm": 660},
            },
        ]
    }

    response = client.post("/readings/bulk", json=bulk_data)

    assert response.status_code == 201
    data = response.json()
    assert data["inserted"] == 3


def test_query_readings(client, sample_enose_sensor):
    """Test querying readings by timestamp."""
    # First, ingest some readings
    readings = [
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"tvoc_ppb": 300},
        },
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:05:00Z",
            "metrics": {"tvoc_ppb": 350},
        },
    ]

    for reading in readings:
        client.post("/readings", json=reading)

    # Query readings since a timestamp
    response = client.get("/readings?since=2025-10-22T09:00:00Z")

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2  # At least our 2 readings
    assert isinstance(data, list)


def test_query_readings_with_sensor_filter(
    client, sample_enose_sensor, sample_clip_sensor
):
    """Test querying readings filtered by sensor ID."""
    # Ingest readings for different sensors
    client.post(
        "/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"tvoc_ppb": 300},
        },
    )

    client.post(
        "/readings",
        json={
            "sensor_id": sample_clip_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"wetness_pct": 20},
        },
    )

    # Query only e-nose readings
    response = client.get(
        f"/readings?since=2025-10-22T09:00:00Z&sensor_id={sample_enose_sensor.id}"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1  # At least our 1 reading
    # All readings should be for the correct sensor
    assert all(r["sensor_id"] == sample_enose_sensor.id for r in data)
