from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import User


def create_user(
    db: Session,
    username: str,
    email: str,
    hashed_password: str,
    full_name: Optional[str] = None,
) -> User:
    """Create a new user."""
    user = User(
        username=username,
        email=email,
        hashed_password=hashed_password,
        full_name=full_name,
        disabled=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, user_id: int) -> Optional[User]:
    """Get a user by ID."""
    stmt = select(User).where(User.id == user_id)
    return db.execute(stmt).scalar_one_or_none()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Get a user by username."""
    stmt = select(User).where(User.username == username)
    return db.execute(stmt).scalar_one_or_none()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get a user by email."""
    stmt = select(User).where(User.email == email)
    return db.execute(stmt).scalar_one_or_none()


def get_all_users(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
    """Get all users with pagination."""
    stmt = select(User).offset(skip).limit(limit)
    return list(db.execute(stmt).scalars().all())


def update_user(
    db: Session,
    user: User,
    email: Optional[str] = None,
    full_name: Optional[str] = None,
    hashed_password: Optional[str] = None,
) -> User:
    """Update user information."""
    if email is not None:
        user.email = email
    if full_name is not None:
        user.full_name = full_name
    if hashed_password is not None:
        user.hashed_password = hashed_password

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User) -> None:
    """Delete a user."""
    db.delete(user)
    db.commit()


def disable_user(db: Session, user: User) -> User:
    """Disable a user account."""
    user.disabled = True
    db.commit()
    db.refresh(user)
    return user


def enable_user(db: Session, user: User) -> User:
    """Enable a user account."""
    user.disabled = False
    db.commit()
    db.refresh(user)
    return user
