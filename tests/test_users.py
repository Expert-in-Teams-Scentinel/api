import pytest


@pytest.fixture
def sample_user(db):
    """Create a sample user."""
    from src.core.security import get_password_hash
    from src.models import User

    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=get_password_hash("testpass123"),
        full_name="Test User",
        disabled=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_headers(client):
    """Get JWT authentication headers for a registered user."""
    register_data = {
        "username": "authuser",
        "email": "auth@example.com",
        "password": "authpass123",
        "full_name": "Auth User",
    }
    client.post("/api/v2/auth/register", json=register_data)

    login_data = {"username": "authuser", "password": "authpass123"}
    response = client.post("/api/v2/auth/token", data=login_data)
    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_register_user(client):
    """Test user registration."""
    user_data = {
        "username": "newuser",
        "email": "new@example.com",
        "password": "newpass123",
        "full_name": "New User",
    }

    response = client.post("/api/v2/auth/register", json=user_data)

    assert response.status_code == 201
    data = response.json()
    assert data["username"] == user_data["username"]
    assert data["email"] == user_data["email"]
    assert data["full_name"] == user_data["full_name"]
    assert "id" in data
    assert data["disabled"] is False
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_username(client, sample_user):
    """Test registration with duplicate username."""
    user_data = {
        "username": sample_user.username,
        "email": "different@example.com",
        "password": "password123",
    }

    response = client.post("/api/v2/auth/register", json=user_data)

    assert response.status_code == 400
    assert "username already registered" in response.json()["detail"].lower()


def test_register_duplicate_email(client, sample_user):
    """Test registration with duplicate email."""
    user_data = {
        "username": "differentuser",
        "email": sample_user.email,
        "password": "password123",
    }

    response = client.post("/api/v2/auth/register", json=user_data)

    assert response.status_code == 400
    assert "email already registered" in response.json()["detail"].lower()


def test_login_success(client, sample_user):
    """Test successful login."""
    login_data = {"username": "testuser", "password": "testpass123"}

    response = client.post("/api/v2/auth/token", data=login_data)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, sample_user):
    """Test login with wrong password."""
    login_data = {"username": "testuser", "password": "wrongpassword"}

    response = client.post("/api/v2/auth/token", data=login_data)

    assert response.status_code == 401
    assert "incorrect username or password" in response.json()["detail"].lower()


def test_login_nonexistent_user(client):
    """Test login with nonexistent username."""
    login_data = {"username": "ghost", "password": "password123"}

    response = client.post("/api/v2/auth/token", data=login_data)

    assert response.status_code == 401


def test_get_current_user(client, auth_headers):
    """Test getting current authenticated user."""
    response = client.get("/api/v2/users/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "authuser"
    assert data["email"] == "auth@example.com"


def test_get_current_user_no_token(client):
    """Test accessing protected endpoint without token."""
    response = client.get("/api/v2/users/me")

    assert response.status_code == 401


def test_get_current_user_invalid_token(client):
    """Test accessing protected endpoint with invalid token."""
    headers = {"Authorization": "Bearer invalid_token_here"}
    response = client.get("/api/v2/users/me", headers=headers)

    assert response.status_code == 401


def test_update_current_user_email(client, auth_headers):
    """Test updating current user's email."""
    update_data = {"email": "newemail@example.com"}

    response = client.put("/api/v2/users/me", json=update_data, headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "newemail@example.com"


def test_update_current_user_password(client, auth_headers):
    """Test updating current user's password."""
    update_data = {"password": "newpass456"}

    response = client.put("/api/v2/users/me", json=update_data, headers=auth_headers)

    assert response.status_code == 200

    login_data = {"username": "authuser", "password": "newpass456"}
    login_response = client.post("/api/v2/auth/token", data=login_data)
    assert login_response.status_code == 200


def test_update_user_duplicate_email(client, auth_headers, sample_user):
    """Test updating to an email already in use."""
    update_data = {"email": sample_user.email}

    response = client.put("/api/v2/users/me", json=update_data, headers=auth_headers)

    assert response.status_code == 400
    assert "email already in use" in response.json()["detail"].lower()


def test_list_users(client, auth_headers, sample_user):
    """Test listing all users."""
    response = client.get("/api/v2/users", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 2


def test_get_user_by_id(client, auth_headers, sample_user):
    """Test getting specific user by ID."""
    response = client.get(f"/api/v2/users/{sample_user.id}", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == sample_user.id
    assert data["username"] == sample_user.username


def test_get_user_not_found(client, auth_headers):
    """Test getting nonexistent user."""
    response = client.get("/api/v2/users/99999", headers=auth_headers)

    assert response.status_code == 404


def test_delete_user(client, auth_headers, sample_user):
    """Test deleting a user."""
    response = client.delete(f"/api/v2/users/{sample_user.id}", headers=auth_headers)

    assert response.status_code == 204

    get_response = client.get(f"/api/v2/users/{sample_user.id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_delete_own_account_prevented(client, db):
    """Test that users cannot delete their own account."""
    from src.core.security import get_password_hash
    from src.models import User

    user = User(
        username="selfdelete",
        email="selfdelete@example.com",
        hashed_password=get_password_hash("pass123"),
        disabled=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    login_data = {"username": "selfdelete", "password": "pass123"}
    token_response = client.post("/api/v2/auth/token", data=login_data)
    token = token_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.delete(f"/api/v2/users/{user.id}", headers=headers)

    assert response.status_code == 400
    assert "cannot delete your own account" in response.json()["detail"].lower()


def test_disable_user(client, auth_headers, sample_user):
    """Test disabling a user account."""
    response = client.post(
        f"/api/v2/users/{sample_user.id}/disable", headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert data["disabled"] is True


def test_disable_own_account_prevented(client, db):
    """Test that users cannot disable their own account."""
    from src.core.security import get_password_hash
    from src.models import User

    user = User(
        username="selfdisable",
        email="selfdisable@example.com",
        hashed_password=get_password_hash("pass123"),
        disabled=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    login_data = {"username": "selfdisable", "password": "pass123"}
    token_response = client.post("/api/v2/auth/token", data=login_data)
    token = token_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(f"/api/v2/users/{user.id}/disable", headers=headers)

    assert response.status_code == 400
    assert "cannot disable your own account" in response.json()["detail"].lower()


def test_enable_user(client, auth_headers, db):
    """Test enabling a disabled user account."""
    from src.core.security import get_password_hash
    from src.models import User

    user = User(
        username="disableduser",
        email="disabled@example.com",
        hashed_password=get_password_hash("pass123"),
        disabled=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    response = client.post(f"/api/v2/users/{user.id}/enable", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["disabled"] is False


def test_disabled_user_cannot_login(client, db):
    """Test that disabled users cannot authenticate."""
    from src.core.security import get_password_hash
    from src.models import User

    user = User(
        username="disabledlogin",
        email="disabledlogin@example.com",
        hashed_password=get_password_hash("pass123"),
        disabled=True,
    )
    db.add(user)
    db.commit()

    login_data = {"username": "disabledlogin", "password": "pass123"}
    token_response = client.post("/api/v2/auth/token", data=login_data)
    token = token_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/v2/users/me", headers=headers)

    assert response.status_code == 400
    assert "inactive user" in response.json()["detail"].lower()
