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


def test_train_model(client, sample_enose_sensor):
    """Test the model training endpoint."""
    # 1. Insert some training data
    training_samples = [
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:00:00Z",
            "metrics": {"temp": 20, "humidity": 50, "action": "idle"}
        },
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:01:00Z",
            "metrics": {"temp": 21, "humidity": 51, "action": "idle"}
        },
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:02:00Z",
            "metrics": {"temp": 80, "humidity": 90, "action": "fire"}
        },
        {
            "sensor_id": sample_enose_sensor.id,
            "ts": "2025-10-22T10:03:00Z",
            "metrics": {"temp": 81, "humidity": 91, "action": "fire"}
        }
    ]

    for sample in training_samples:
        response = client.post("/api/v2/readings/training", json=sample)
        assert response.status_code == 201

    # 2. Trigger training
    response = client.post("/api/v2/readings/train")
    
    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Training completed successfully"
    assert "details" in data
    assert data["details"]["sample_count"] == 4


def test_predict_bulk(client):
    """Test the bulk prediction endpoint."""
    # Prepare bulk request
    bulk_request = {
        "readings": [
            {"metrics": {"temp": 20, "humidity": 50}},
            {"metrics": {"temp": 80, "humidity": 90}}
        ]
    }

    response = client.post("/api/v2/readings/predict/bulk", json=bulk_request)

    # Assertions
    assert response.status_code == 200
    predictions = response.json()
    assert isinstance(predictions, list)
    assert len(predictions) == 2
    
    # Check structure of first prediction
    first_pred = predictions[0]
    assert "individual_predictions" in first_pred
    assert "predicted_label" in first_pred
    assert "vote_scores" in first_pred
