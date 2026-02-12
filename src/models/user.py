"""User authentication and session models."""

from datetime import datetime, timedelta
from typing import Optional
import hashlib
import secrets

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin


# Invite code required for signup
INVITE_CODE = "202420276996"

# JWT Secret
JWT_SECRET = "CHICAGOISAWINDYCITY2024"
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24 * 7  # 7 days


class User(Base, TimestampMixin):
    """User account for authentication."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)

    # Profile
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)

    # Auth
    password_hash: Mapped[str] = mapped_column(String(255))

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Timestamps
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    sessions: Mapped[list["Session"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    portfolio: Mapped[Optional["Portfolio"]] = relationship(back_populates="user", uselist=False)
    positions: Mapped[list["Position"]] = relationship(back_populates="user")
    trades: Mapped[list["Trade"]] = relationship(back_populates="user")
    watchlist: Mapped[list["Watchlist"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User {self.username}>"

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password with salt."""
        salt = "agentic_trader_salt_2024"
        return hashlib.sha256(f"{password}{salt}".encode()).hexdigest()

    def verify_password(self, password: str) -> bool:
        """Verify password against hash."""
        return self.password_hash == self.hash_password(password)

    @staticmethod
    def validate_invite_code(code: str) -> bool:
        """Validate invite code for signup."""
        return code == INVITE_CODE


class Session(Base, TimestampMixin):
    """User sessions for JWT token management."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    # Token
    token: Mapped[str] = mapped_column(String(500), unique=True, index=True)
    refresh_token: Mapped[Optional[str]] = mapped_column(String(500), unique=True)

    # Device info
    device_info: Mapped[Optional[str]] = mapped_column(String(255))
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))

    # Validity
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationship
    user: Mapped["User"] = relationship(back_populates="sessions")

    def __repr__(self) -> str:
        return f"<Session {self.id} user={self.user_id}>"

    @property
    def is_expired(self) -> bool:
        """Check if session is expired."""
        now = datetime.utcnow()
        expires = self.expires_at.replace(tzinfo=None) if self.expires_at.tzinfo else self.expires_at
        return now > expires

    @staticmethod
    def generate_token() -> str:
        """Generate a secure random token."""
        return secrets.token_urlsafe(32)


# Import these at the bottom to avoid circular imports
from src.models.portfolio import Portfolio, Position, Trade, Watchlist
