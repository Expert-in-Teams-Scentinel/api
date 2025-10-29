def test_ingest_reading(client, sample_enose_sensor):
    """Test ingesting a single reading."""
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {
            "data1": 300,
            "data2": 650,
            "data3": 800,
            "data4": 1200,
            "data5": 950,
            "action": 1,
        },
    }

    response = client.post("/api/v1/readings", json=reading_data)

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
                "metrics": {
                    "data1": 300,
                    "data2": 650,
                    "data3": 800,
                    "data4": 1200,
                    "data5": 950,
                    "action": 1,
                },
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:01:00Z",
                "metrics": {
                    "data1": 320,
                    "data2": 670,
                    "data3": 820,
                    "data4": 1220,
                    "data5": 970,
                    "action": 2,
                },
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:02:00Z",
                "metrics": {
                    "data1": 310,
                    "data2": 660,
                    "data3": 810,
                    "data4": 1210,
                    "data5": 960,
                    "action": 1,
                },
            },
        ]
    }

    response = client.post("/api/v1/readings/bulk", json=bulk_data)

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
            "metrics": {
                "data1": 300,
                "data2": 650,
                "data3": 800,
                "data4": 1200,
                "data5": 950,
                "action": 0,
            },
        },
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:05:00Z",
            "metrics": {
                "data1": 350,
                "data2": 700,
                "data3": 850,
                "data4": 1250,
                "data5": 1000,
                "action": 1,
            },
        },
    ]

    for reading in readings:
        client.post("/api/v1/readings", json=reading)

    # Query readings since a timestamp
    response = client.get("/api/v1/readings?since=2025-10-22T09:00:00Z")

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
        "/api/v1/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {
                "data1": 300,
                "data2": 650,
                "data3": 800,
                "data4": 1200,
                "data5": 950,
                "action": 1,
            },
        },
    )

    client.post(
        "/api/v1/readings",
        json={
            "sensor_id": sample_clip_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {
                "data1": 200,
                "data2": 550,
                "data3": 700,
                "data4": 1100,
                "data5": 850,
                "action": 0,
            },
        },
    )

    # Query only e-nose readings
    response = client.get(
        f"/api/v1/readings?since=2025-10-22T09:00:00Z&sensor_id={sample_enose_sensor.id}"
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1  # At least our 1 reading
    # All readings should be for the correct sensor
    assert all(r["sensor_id"] == sample_enose_sensor.id for r in data)
