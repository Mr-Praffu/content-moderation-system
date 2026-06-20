from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import SessionLocal
from models import User

import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# ================= JWT SETTINGS =================

SECRET_KEY = "a_very_secret_key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# ================= PASSWORD HASH =================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login/")


def hash_password(password):
    password = str(password)
    password = password.strip()
    password = password[:72]   # bcrypt safety
    return pwd_context.hash(password)


def verify_password(plain, hashed) -> bool:
    return pwd_context.verify(plain, hashed)


# ================= JWT TOKEN =================

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(lambda: SessionLocal())
):
    credentials_exception = HTTPException(401, "Could not validate credentials")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()

    if user is None:
        raise credentials_exception

    if not user.is_verified:
        raise HTTPException(403, "Email not verified")

    return user


# ================= OTP GENERATOR =================

def generate_otp():
    return str(random.randint(100000, 999999))


# ================= EMAIL SENDER =================

SMTP_EMAIL = "prafullawalunj125@gmail.com"
SMTP_PASSWORD = "xkvu gtpc sxjy pfzt"
OTP_DEMO_FALLBACK = True


def send_otp_email(receiver_email, otp_code):
    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_EMAIL
        msg["To"] = receiver_email
        msg["Subject"] = "Your Social App OTP Verification"

        body = f"""
Hello

Your OTP is: {otp_code}

This OTP will expire in 5 minutes.

If you did not request this, please ignore.

Social Moderation AI System
"""
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_PASSWORD)
        server.sendmail(SMTP_EMAIL, receiver_email, msg.as_string())
        server.quit()

        print("OTP email sent")
        return True
    except Exception as e:
        print("Email send error:", e)
        return False
