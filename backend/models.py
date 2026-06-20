from sqlalchemy import (
    Column, Integer, String, Text, ForeignKey, DateTime, Boolean
)
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime, timedelta


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)

    hashed_pw = Column(String(128), nullable=False)

    # ⭐ NEW FIELD → email verification status
    is_verified = Column(Boolean, default=False)

    posts = relationship("Post", back_populates="author")


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)
    image_path = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    is_flagged = Column(Boolean, default=False)
    flag_reasons = Column(Text, nullable=True)

    author_id = Column(Integer, ForeignKey("users.id"))
    author = relationship("User", back_populates="posts")


# ⭐ NEW TABLE → OTP storage
class OTP(Base):
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True, index=True)

    email = Column(String(120), nullable=False, index=True)
    code = Column(String(6), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    # ⭐ OTP valid for 5 minutes
    expires_at = Column(
        DateTime,
        default=lambda: datetime.utcnow() + timedelta(minutes=5)
    )