from src.models.incidents import Incident


def test_predict_reading_side_effect(client, db, sample_enose_sensor):
    """Test that ingesting a reading triggers a prediction and creates an incident."""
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

    # Verify incident created
    incident = db.query(Incident).first()
    assert incident is not None
    assert incident.sensor_id == sample_enose_sensor.id
    assert "predicted_label" in incident.metrics


def test_no_prediction_for_training_data(client, db, sample_enose_sensor):
    """Test that ingesting a training reading does NOT trigger a prediction."""
    reading_data = {
        "sensor_id": sample_enose_sensor.id,
        "ts": "2025-10-22T10:00:00Z",
        "metrics": {"accel_x": 0.1, "training": True},
    }

    response = client.post("/api/v2/readings", json=reading_data)
    assert response.status_code == 201

    # Verify NO incident created
    incident = db.query(Incident).first()
    assert incident is None
