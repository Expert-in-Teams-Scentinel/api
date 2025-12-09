def test_list_training_data(client, sample_enose_sensor):
    """Test listing training data readings."""
    # Ingest mixed data
    bulk_data = {
        "readings": [
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:00:00Z",
                "metrics": {"val": 1, "training": True},
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:01:00Z",
                "metrics": {"val": 2, "training": False},
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:02:00Z",
                "metrics": {"val": 3},  # No training flag
            },
        ]
    }
    client.post("/api/v2/readings/bulk", json=bulk_data)

    # Query training data
    response = client.get("/api/v2/readings/training")
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["metrics"]["training"] is True
    assert data[0]["ts"] == "2025-10-22T10:00:00Z"


def test_list_training_data_v1_not_found(client):
    """Test that V1 does NOT have the training endpoint."""
    response = client.get("/api/v1/readings/training")
    assert response.status_code == 404
