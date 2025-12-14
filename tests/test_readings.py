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

    response = client.post("/api/v2/readings", json=reading_data)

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

    response = client.post("/api/v2/readings/bulk", json=bulk_data)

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
        client.post("/api/v2/readings", json=reading)

    # Query readings since a timestamp
    response = client.get("/api/v2/readings?since=2025-10-22T09:00:00Z")

    assert response.status_code == 200
    result = response.json()
    assert "data" in result
    assert len(result["data"]) >= 2  # At least our 2 readings
    assert isinstance(result["data"], list)


def test_query_readings_with_sensor_filter(
    client, sample_enose_sensor, sample_clip_sensor
):
    """Test querying readings filtered by sensor ID."""
    # Ingest readings for different sensors
    client.post(
        "/api/v2/readings",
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
        "/api/v2/readings",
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
        f"/api/v2/readings?since=2025-10-22T09:00:00Z&sensor_id={sample_enose_sensor.id}"
    )

    assert response.status_code == 200
    result = response.json()
    assert "data" in result
    assert len(result["data"]) >= 1  # At least our 1 reading
    # All readings should be for the correct sensor
    assert all(r["sensor_id"] == sample_enose_sensor.id for r in result["data"])


def test_readings_pagination_limit_and_offset(client, sample_enose_sensor):
    """Test pagination with limit and offset parameters."""
    # Create 10 readings
    for i in range(10):
        client.post(
            "/api/v2/readings",
            json={
                "sensor_id": sample_enose_sensor.id,
                "ts": f"2025-10-22T10:{i:02d}:00Z",
                "metrics": {"value": i * 10},
            },
        )

    # Test first page (limit 3)
    response = client.get("/api/v2/readings?limit=3&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 3
    assert data["total"] >= 10
    assert data["limit"] == 3
    assert data["offset"] == 0
    assert data["has_more"] is True

    # Test second page (offset 3)
    response = client.get("/api/v2/readings?limit=3&offset=3")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 3
    assert data["offset"] == 3

    # Test last page
    response = client.get("/api/v2/readings?limit=3&offset=9")
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) >= 1
    assert data["has_more"] is False


def test_readings_pagination_order(client, sample_enose_sensor):
    """Test ordering readings by timestamp."""
    # Create readings with specific timestamps
    timestamps = [
        "2025-10-22T10:00:00Z",
        "2025-10-22T10:05:00Z",
        "2025-10-22T10:02:00Z",
    ]

    for ts in timestamps:
        client.post(
            "/api/v2/readings",
            json={
                "sensor_id": sample_enose_sensor.id,
                "ts": ts,
                "metrics": {"value": 100},
            },
        )

    # Test ascending order (default)
    response = client.get("/api/v2/readings?order=asc")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data[0]["ts"] <= data[-1]["ts"]

    # Test descending order
    response = client.get("/api/v2/readings?order=desc")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data[0]["ts"] >= data[-1]["ts"]


def test_readings_pagination_until_parameter(client, sample_enose_sensor):
    """Test filtering readings by until timestamp."""
    # Create readings at different times
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"value": 100},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T12:00:00Z",
            "metrics": {"value": 200},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T14:00:00Z",
            "metrics": {"value": 300},
        },
    )

    # Query with since and until
    response = client.get(
        "/api/v2/readings?since=2025-10-22T09:00:00Z&until=2025-10-22T13:00:00Z"
    )
    assert response.status_code == 200
    data = response.json()["data"]

    # Should only get readings before 13:00
    for reading in data:
        assert reading["ts"] <= "2025-10-22T13:00:00Z"


def test_latest_reading_per_sensor(client, sample_enose_sensor, sample_clip_sensor):
    """Test getting the latest reading for each sensor."""
    # Create multiple readings for each sensor
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"value": 100},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T12:00:00Z",
            "metrics": {"value": 200},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_clip_sensor.id,
            "ts": "2025-10-22T11:00:00Z",
            "metrics": {"value": 150},
        },
    )

    response = client.get("/api/v2/readings/latest")
    assert response.status_code == 200
    data = response.json()

    # Should have latest reading for each sensor
    sensor_ids = {item["sensor_id"] for item in data}
    assert sample_enose_sensor.id in sensor_ids
    assert sample_clip_sensor.id in sensor_ids

    # Verify latest timestamps
    for item in data:
        if item["sensor_id"] == sample_enose_sensor.id:
            assert item["latest_reading"]["ts"] == "2025-10-22T12:00:00Z"
            assert item["latest_reading"]["metrics"]["value"] == 200
        elif item["sensor_id"] == sample_clip_sensor.id:
            assert item["latest_reading"]["ts"] == "2025-10-22T11:00:00Z"
            assert item["latest_reading"]["metrics"]["value"] == 150


def test_latest_reading_with_sensor_filter(
    client, sample_enose_sensor, sample_clip_sensor
):
    """Test getting latest reading for a specific sensor."""
    # Create readings
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"value": 100},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_clip_sensor.id,
            "ts": "2025-10-22T11:00:00Z",
            "metrics": {"value": 150},
        },
    )

    response = client.get(f"/api/v2/readings/latest?sensor_id={sample_enose_sensor.id}")
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["sensor_id"] == sample_enose_sensor.id


def test_rolling_averages_basic(client, sample_enose_sensor):
    """Test calculating rolling averages for a metric."""
    # Create readings with numeric metric
    for i in range(5):
        client.post(
            "/api/v2/readings",
            json={
                "sensor_id": sample_enose_sensor.id,
                "ts": f"2025-10-22T10:{i:02d}:00Z",
                "metrics": {"temperature": 20.0 + i},
            },
        )

    response = client.get("/api/v2/readings/averages?metric_name=temperature")
    assert response.status_code == 200
    data = response.json()

    assert len(data) > 0
    temp_avg = next(
        (item for item in data if item["sensor_id"] == sample_enose_sensor.id), None
    )
    assert temp_avg is not None
    assert "average" in temp_avg
    # Average of 20, 21, 22, 23, 24 = 22
    assert abs(temp_avg["average"] - 22.0) < 0.01


def test_rolling_averages_with_filters(client, sample_enose_sensor):
    """Test rolling averages with time filters."""
    # Create readings
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"value": 10},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T12:00:00Z",
            "metrics": {"value": 20},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T14:00:00Z",
            "metrics": {"value": 30},
        },
    )

    # Filter to only include first two readings
    response = client.get(
        "/api/v2/readings/averages?metric_name=value&since=2025-10-22T09:00:00Z&until=2025-10-22T13:00:00Z"
    )
    assert response.status_code == 200
    data = response.json()

    avg_item = next(
        (item for item in data if item["sensor_id"] == sample_enose_sensor.id), None
    )
    assert avg_item is not None
    # Average of 10 and 20 = 15
    assert abs(avg_item["average"] - 15.0) < 0.01


def test_rolling_averages_non_numeric_metric(client, sample_enose_sensor):
    """Test that non-numeric metrics are skipped in averages."""
    # Create readings with non-numeric metric
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"status": "online"},
        },
    )

    response = client.get("/api/v2/readings/averages?metric_name=status")
    assert response.status_code == 200
    data = response.json()

    # Should return empty or skip the sensor with no numeric values
    sensor_avg = next(
        (item for item in data if item["sensor_id"] == sample_enose_sensor.id), None
    )
    # Sensor should be skipped or have None/null average
    assert sensor_avg is None or sensor_avg.get("average") is None


def test_datetime_format_in_response(client, sample_enose_sensor):
    """Test that datetime fields are properly formatted in responses."""
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"value": 100},
        },
    )

    response = client.get("/api/v2/readings")
    assert response.status_code == 200
    data = response.json()["data"]

    # Verify datetime format (ISO 8601)
    assert len(data) > 0
    ts = data[0]["ts"]
    assert isinstance(ts, str)
    assert "T" in ts  # ISO format contains 'T' separator


def test_ingest_reading_v1(client, sample_enose_sensor):
    """Test ingesting a single reading v1."""
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {
            "data1": 300,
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


def test_list_readings_v1(client, sample_enose_sensor):
    """Test listing readings v1."""
    # Ingest a reading first
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {"data1": 300},
    }
    client.post("/api/v1/readings", json=reading_data)

    response = client.get("/api/v1/readings")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["sensor_id"] == sample_enose_sensor.id


def test_ingest_bulk_readings_v1(client, sample_enose_sensor):
    """Test ingesting multiple readings at once v1."""
    bulk_data = {
        "readings": [
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:00:00Z",
                "metrics": {"data1": 300},
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:01:00Z",
                "metrics": {"data1": 320},
            },
        ]
    }

    response = client.post("/api/v1/readings/bulk", json=bulk_data)

    assert response.status_code == 201
    data = response.json()
    assert data["inserted"] == 2


def test_list_training_readings(client, sample_enose_sensor):
    """Test listing training readings."""
    # Ingest a training reading
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {"data1": 300, "training": True},
    }
    client.post("/api/v2/readings", json=reading_data)

    response = client.get("/api/v2/readings/training")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    # Note: The response format might depend on implementation, assuming list of readings
    # If it returns paginated response, this assertion might need adjustment.
    # Based on list_training_readings in controller, it returns list[ReadingResponse]
    assert len(data) >= 1
    assert data[0]["metrics"].get("training") is True


def test_get_latest_readings(client, sample_enose_sensor):
    """Test getting latest readings."""
    # Ingest some readings
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"val": 1},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:01:00Z",
            "metrics": {"val": 2},
        },
    )

    response = client.get("/api/v2/readings/latest")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

    # Find our sensor in the list
    sensor_latest = next(
        (item for item in data if item["sensor_id"] == sample_enose_sensor.id), None
    )
    assert sensor_latest is not None
    assert sensor_latest["latest_reading"]["metrics"]["val"] == 2


def test_get_readings_count(client, sample_enose_sensor):
    """Test getting total count of all readings."""
    # Get initial count
    response = client.get("/api/v2/readings/count")
    assert response.status_code == 200
    initial_data = response.json()
    assert "total" in initial_data
    initial_count = initial_data["total"]

    # Ingest some readings
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"val": 1},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:01:00Z",
            "metrics": {"val": 2},
        },
    )

    # Verify count increased by 2
    response = client.get("/api/v2/readings/count")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert data["total"] == initial_count + 2


def test_list_readings_with_action(client, sample_enose_sensor):
    """Test listing readings that have action different from 'no_action'."""
    # Ingest readings with different action values
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"val": 1, "action": "no_action"},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:01:00Z",
            "metrics": {"val": 2, "action": 1},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:02:00Z",
            "metrics": {"val": 3, "action": 0},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:03:00Z",
            "metrics": {"val": 4, "action": 2},
        },
    )
    client.post(
        "/api/v2/readings",
        json={
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:04:00Z",
            "metrics": {"val": 5},  # no action field
        },
    )

    # Get readings with action (should exclude "no_action" and None)
    response = client.get("/api/v2/readings/with-action")
    assert response.status_code == 200
    data = response.json()
    
    assert "data" in data
    assert "total" in data
    
    # Should include readings with action 0, 1, 2 (numeric actions)
    # Should exclude "no_action" and readings without action field
    action_readings = [r for r in data["data"] if r["sensor_id"] == sample_enose_sensor.id]
    
    # Filter to only the readings we just created (by checking metrics)
    test_readings = [r for r in action_readings if "val" in r["metrics"]]
    
    # We should have 3 readings: action 0, 1, and 2
    assert len([r for r in test_readings if r["metrics"].get("action") not in ["no_action", None]]) >= 3
    
    # Verify no "no_action" readings are included
    for reading in test_readings:
        assert reading["metrics"].get("action") != "no_action"
        assert reading["metrics"].get("action") is not None
