def test_create_room(client):
    """Test creating a new room."""
    room_data = {"name": "Conference Room A"}

    response = client.post("/api/v2/rooms", json=room_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == room_data["name"]
    assert "id" in data


def test_get_room(client, sample_room):
    """Test getting room details."""
    response = client.get(f"/api/v2/rooms/{sample_room.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_room.id
    assert data["name"] == sample_room.name


def test_get_room_not_found(client):
    """Test getting non-existent room."""
    response = client.get("/api/v2/rooms/99999")

    assert response.status_code == 404
    data = response.json()
    assert "detail" in data


def test_list_rooms(client, db):
    """Test listing all rooms."""
    from src.models import Room

    room1 = Room(name="Room 101")
    room2 = Room(name="Room 102")
    room3 = Room(name="Room 103")
    db.add_all([room1, room2, room3])
    db.commit()

    response = client.get("/api/v2/rooms")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert all(isinstance(room, dict) for room in data)
    assert all("id" in room and "name" in room for room in data)
    room_names = {room["name"] for room in data}
    assert room_names == {"Room 101", "Room 102", "Room 103"}


def test_create_room_empty_name(client):
    """Test creating room with empty name fails validation."""
    room_data = {"name": ""}

    response = client.post("/api/v2/rooms", json=room_data)

    assert response.status_code == 422
