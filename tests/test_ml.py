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


def test_bulk_ingest_mixed_training_and_prediction(client, db, sample_enose_sensor):
    """Test bulk ingestion with a mix of training and prediction data."""
    bulk_data = {
        "readings": [
            {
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
                    # No training flag -> should predict
                },
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:01:00Z",
                "metrics": {
                    "accel_x": 0.5,
                    "training": True,  # Training flag -> should NOT predict
                },
            },
            {
                "sensor_id": sample_enose_sensor.id,
                "ts": "2025-10-22T10:02:00Z",
                "metrics": {
                    "accel_x": 0.9,
                    "training": False,  # Explicit False -> should predict
                },
            },
        ]
    }

    response = client.post("/api/v2/readings/bulk", json=bulk_data)
    assert response.status_code == 201
    assert response.json()["inserted"] == 3

    # Verify incidents created
    incidents = db.query(Incident).all()
    assert len(incidents) == 2  # Only 2 should have triggered predictions

    # Verify timestamps to ensure correct ones were predicted
    timestamps = sorted([i.ts for i in incidents])
    # Normalize timestamps for comparison (DB might return +00:00 instead of Z)
    normalized_timestamps = [t.replace("+00:00", "Z") for t in timestamps]
    assert "2025-10-22T10:00:00Z" in normalized_timestamps
    assert "2025-10-22T10:02:00Z" in normalized_timestamps
