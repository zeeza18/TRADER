"""Authentication service with JWT."""

from datetime import datetime, timedelta
from typing import Optional

import jwt
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session as DBSession, sessionmaker

from src.core.config import settings
from src.core.logging import get_logger
from src.models import User, Session, Portfolio, INVITE_CODE, JWT_SECRET, JWT_ALGORITHM

logger = get_logger(__name__)


class AuthService:
    """Handles user authentication, signup, and JWT management."""

    def __init__(self):
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)

    def _get_db(self) -> DBSession:
        return self.SessionLocal()

    def signup(
        self,
        name: str,
        email: str,
        phone: str,
        username: str,
        password: str,
        invite_code: str,
    ) -> dict:
        """
        Register a new user.

        Requires valid invite code: 202420276996
        """
        # Validate invite code
        if invite_code != INVITE_CODE:
            return {"success": False, "error": "Invalid invite code"}

        db = self._get_db()
        try:
            # Check if user exists
            existing = db.execute(
                select(User).where(
                    (User.email == email) |
                    (User.username == username) |
                    (User.phone == phone)
                )
            ).scalar_one_or_none()

            if existing:
                if existing.email == email:
                    return {"success": False, "error": "Email already registered"}
                if existing.username == username:
                    return {"success": False, "error": "Username already taken"}
                if existing.phone == phone:
                    return {"success": False, "error": "Phone number already registered"}

            # Create user
            user = User(
                name=name,
                email=email,
                phone=phone,
                username=username,
                password_hash=User.hash_password(password),
                is_active=True,
                is_verified=True,  # Auto-verify since invite code used
            )
            db.add(user)
            db.flush()  # Get user ID

            # Create portfolio for user
            portfolio = Portfolio(
                user_id=user.id,
                initial_capital=settings.initial_capital,
                current_capital=settings.initial_capital,
                cash_available=settings.initial_capital,
            )
            db.add(portfolio)

            db.commit()

            logger.info(f"New user registered: {username}")
            return {
                "success": True,
                "user_id": user.id,
                "username": user.username,
                "message": "Account created successfully",
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Signup error: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    def login(self, username_or_email: str, password: str, device_info: str = None, ip_address: str = None) -> dict:
        """
        Login user and return JWT token.
        """
        db = self._get_db()
        try:
            # Find user
            user = db.execute(
                select(User).where(
                    (User.username == username_or_email) |
                    (User.email == username_or_email)
                )
            ).scalar_one_or_none()

            if not user:
                return {"success": False, "error": "User not found"}

            if not user.verify_password(password):
                return {"success": False, "error": "Invalid password"}

            if not user.is_active:
                return {"success": False, "error": "Account is disabled"}

            # Generate JWT
            token_data = {
                "user_id": user.id,
                "username": user.username,
                "exp": datetime.utcnow() + timedelta(hours=24 * 7),  # 7 days
                "iat": datetime.utcnow(),
            }
            token = jwt.encode(token_data, JWT_SECRET, algorithm=JWT_ALGORITHM)

            # Create session
            session = Session(
                user_id=user.id,
                token=token,
                device_info=device_info,
                ip_address=ip_address,
                expires_at=token_data["exp"],
                is_valid=True,
            )
            db.add(session)

            # Update last login
            user.last_login = datetime.utcnow()
            db.commit()

            logger.info(f"User logged in: {user.username}")
            return {
                "success": True,
                "token": token,
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "username": user.username,
                    "email": user.email,
                },
                "expires_at": token_data["exp"].isoformat(),
            }

        except Exception as e:
            db.rollback()
            logger.error(f"Login error: {e}")
            return {"success": False, "error": str(e)}
        finally:
            db.close()

    def verify_token(self, token: str) -> dict:
        """Verify JWT token and return user info."""
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            user_id = payload.get("user_id")

            db = self._get_db()
            try:
                # Check session is valid
                session = db.execute(
                    select(Session).where(
                        Session.token == token,
                        Session.is_valid == True
                    )
                ).scalar_one_or_none()

                if not session:
                    return {"valid": False, "error": "Session not found or invalidated"}

                if session.is_expired:
                    return {"valid": False, "error": "Session expired"}

                # Get user
                user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
                if not user or not user.is_active:
                    return {"valid": False, "error": "User not found or inactive"}

                return {
                    "valid": True,
                    "user_id": user.id,
                    "username": user.username,
                }
            finally:
                db.close()

        except jwt.ExpiredSignatureError:
            return {"valid": False, "error": "Token expired"}
        except jwt.InvalidTokenError as e:
            return {"valid": False, "error": f"Invalid token: {e}"}

    def logout(self, token: str) -> dict:
        """Invalidate a session."""
        db = self._get_db()
        try:
            session = db.execute(
                select(Session).where(Session.token == token)
            ).scalar_one_or_none()

            if session:
                session.is_valid = False
                db.commit()
                return {"success": True, "message": "Logged out"}
            return {"success": False, "error": "Session not found"}
        finally:
            db.close()

    def get_user(self, user_id: int) -> Optional[dict]:
        """Get user by ID."""
        db = self._get_db()
        try:
            user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
            if user:
                return {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "phone": user.phone,
                    "username": user.username,
                    "is_active": user.is_active,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "last_login": user.last_login.isoformat() if user.last_login else None,
                }
            return None
        finally:
            db.close()

    def change_password(self, user_id: int, old_password: str, new_password: str) -> dict:
        """Change user password."""
        db = self._get_db()
        try:
            user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
            if not user:
                return {"success": False, "error": "User not found"}

            if not user.verify_password(old_password):
                return {"success": False, "error": "Current password is incorrect"}

            user.password_hash = User.hash_password(new_password)

            # Invalidate all sessions except current
            db.query(Session).filter(Session.user_id == user_id).update({"is_valid": False})

            db.commit()
            return {"success": True, "message": "Password changed. Please login again."}
        except Exception as e:
            db.rollback()
            return {"success": False, "error": str(e)}
        finally:
            db.close()
