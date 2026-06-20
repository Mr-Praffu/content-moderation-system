from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base, SessionLocal
from models import User, OTP
from models import Post as PostModel
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    generate_otp,
    send_otp_email,
    OTP_DEMO_FALLBACK
)
from moderation import moderate_text, moderate_image
from schemas import UserCreate, UserLogin, Post
from typing import List
from datetime import datetime
from fastapi.staticfiles import StaticFiles


# ================= INIT =================

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def read_root():
    return {"message": "Server running 🚀"}


# ================= SIGNUP → SEND OTP =================

@app.post("/signup/")
def signup(user: UserCreate, db: Session = Depends(get_db)):

    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(400, "Email already registered")

    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(400, "Username already taken")

    otp_code = generate_otp()

    otp_entry = OTP(
        email=user.email,
        code=otp_code,
        created_at=datetime.utcnow()
    )

    db.add(otp_entry)
    db.commit()

    email_sent = send_otp_email(user.email, otp_code)

    if email_sent:
        return {"message": "OTP sent to email"}

    if OTP_DEMO_FALLBACK:
        return {
            "message": "Email delivery failed. Using demo OTP fallback.",
            "demo_otp": otp_code
        }

    raise HTTPException(500, "Failed to send OTP email. Check SMTP credentials.")


# ================= VERIFY OTP → CREATE USER =================

@app.post("/verify-otp/")
def verify_otp(user: UserCreate, otp: str, db: Session = Depends(get_db)):

    record = (
        db.query(OTP)
        .filter(OTP.email == user.email, OTP.code == otp)
        .order_by(OTP.created_at.desc())
        .first()
    )

    if not record:
        raise HTTPException(400, "Invalid OTP")

    if record.expires_at < datetime.utcnow():
        raise HTTPException(400, "OTP expired")

    new_user = User(
        username=user.username,
        email=user.email,
        hashed_pw=hash_password(user.password),
        is_verified=True
    )

    db.add(new_user)
    db.commit()

    return {"message": "Account verified. Please login."}


# ================= LOGIN =================

@app.post("/login/")
def login(data: UserLogin, db: Session = Depends(get_db)):

    user = db.query(User).filter(User.username == data.username).first()

    if not user or not verify_password(data.password, user.hashed_pw):
        raise HTTPException(401, "Invalid credentials")

    if not user.is_verified:
        raise HTTPException(403, "Email not verified")

    token = create_access_token({"sub": user.username})

    return {"access_token": token, "token_type": "bearer"}


# ================= READ POSTS =================

@app.get("/posts/", response_model=List[Post])
def read_posts(db: Session = Depends(get_db)):

    posts = (
        db.query(PostModel)
        .filter(PostModel.is_flagged == False)
        .order_by(PostModel.created_at.desc())
        .all()
    )

    return posts


# ================= CREATE POST =================

@app.post("/posts/", response_model=Post)
async def create_post(
    text: str = Form(None),
    image: UploadFile = File(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):

    import os

    # ⭐ at least one required
    if not text and not image:
        raise HTTPException(400, "Post must contain text or image")

    # ⭐ TEXT moderation
    text_flag = False
    text_score = 0.0
    if text:
        text_flag, text_score = moderate_text(text)

    # ⭐ IMAGE moderation
    image_flag = False
    img_label = img_score = None
    img_path = None

    if image:
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

        if not os.path.exists(UPLOAD_DIR):
            os.makedirs(UPLOAD_DIR)

        save_path = os.path.join(UPLOAD_DIR, image.filename)
        img_path = f"uploads/{image.filename}"

        with open(save_path, "wb") as f:
            f.write(await image.read())

        image_flag, img_label, img_score = moderate_image(save_path)

    is_flagged = text_flag or image_flag

    reasons = []
    if text_flag:
        reasons.append(f"toxic_text:{text_score:.2f}")
    if image_flag:
        reasons.append(f"image:{img_label}:{img_score:.2f}")

    db_post = PostModel(
        text=text if text else "",
        image_path=img_path,
        is_flagged=is_flagged,
        flag_reasons=",".join(reasons) if reasons else None,
        author_id=current_user.id
    )

    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    if is_flagged:
        raise HTTPException(403, f"Content flagged: {','.join(reasons)}")

    return {
        "id": db_post.id,
        "text": db_post.text,
        "image_path": db_post.image_path,
        "created_at": db_post.created_at,
        "author": {"username": current_user.username},
        "is_flagged": db_post.is_flagged,
        "flag_reasons": db_post.flag_reasons,
    }

# ================= DELETE POST =================

@app.delete("/posts/{post_id}")
async def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    post = db.query(PostModel).filter(PostModel.id == post_id).first()

    if not post:
        raise HTTPException(404, "Post not found")

    if post.author_id != current_user.id:
        raise HTTPException(403, "Not allowed")

    db.delete(post)
    db.commit()

    return {"message": "Post deleted"}
