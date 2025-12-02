def test_predict_reading(client, sample_enose_sensor):
    """Test predicting based on a reading."""
    # Create a reading to predict against.
    # We provide dummy metrics because the model expects specific features,
    # but for this integration test we only verify the execution flow.
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {
            "accel_x": 0.1,
            "accel_y": 0.2,
            "accel_z": 0.3,
            "gyro_x": 0.1,
            "gyro_y": 0.2,
            "gyro_z": 0.3,
            "mag_x": 0.1,
            "mag_y": 0.2,
            "mag_z": 0.3,
            "temp": 25.0,
            "humidity": 50.0,
        },
    }

    response = client.post("/api/v2/readings", json=reading_data)
    assert response.status_code == 201
    reading_id = response.json()["id"]

    # Call predict endpoint
    response = client.get(f"/api/v2/readings/{reading_id}/predict")

    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert "individual_predictions" in data
    assert "predicted_label" in data
    assert "vote_scores" in data
