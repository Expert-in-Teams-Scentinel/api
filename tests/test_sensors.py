def test_register_sensor(client):
    """Test sensor registration."""
    sensor_data = {
        "name": "New E-Nose Sensor",
        "kind": "room_enose",
        "room_id": None,
        "patient_id": None,
        "meta": {"location": "corner"},
    }

    response = client.post("/api/v2/sensors", json=sensor_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == sensor_data["name"]
    assert data["kind"] == sensor_data["kind"]
    assert "id" in data
    assert data["meta"] == sensor_data["meta"]


def test_get_sensor(client, sample_enose_sensor):
    """Test getting sensor details."""
    response = client.get(f"/api/v2/sensors/{sample_enose_sensor.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_enose_sensor.id
    assert data["kind"] == sample_enose_sensor.kind
    assert "name" in data


def test_get_sensor_not_found(client):
    """Test getting non-existent sensor."""
    response = client.get("/api/v2/sensors/99999")

    assert response.status_code == 404
    data = response.json()
    assert "detail" in data


def test_register_sensor_invalid_kind(client):
    """Test sensor registration with invalid kind."""
    sensor_data = {"name": "Invalid Sensor", "kind": "invalid_type", "meta": {}}

    response = client.post("/api/v2/sensors", json=sensor_data)

    assert response.status_code == 422  # Validation error


def test_list_sensors_v2(client, sample_enose_sensor):
    """Test listing sensors v2."""
    response = client.get("/api/v2/sensors")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["id"] == sample_enose_sensor.id


def test_list_sensors_v1(client, sample_enose_sensor):
    """Test listing sensors v1."""
    response = client.get("/api/v1/sensors")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["id"] == sample_enose_sensor.id


def test_register_sensor_v1(client):
    """Test sensor registration v1."""
    sensor_data = {
        "name": "New E-Nose Sensor V1",
        "kind": "room_enose",
        "room_id": None,
        "meta": {"location": "corner"},
    }

    response = client.post("/api/v1/sensors", json=sensor_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == sensor_data["name"]
    assert data["kind"] == sensor_data["kind"]
    assert "id" in data
    assert data["meta"] == sensor_data["meta"]


def test_get_sensor_v1(client, sample_enose_sensor):
    """Test getting sensor details v1."""
    response = client.get(f"/api/v1/sensors/{sample_enose_sensor.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_enose_sensor.id
    assert data["kind"] == sample_enose_sensor.kind
    assert "name" in data
