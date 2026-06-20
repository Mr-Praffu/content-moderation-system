# SMCM - Social Media Content Moderation

This project is a full-stack moderation system with:

- FastAPI backend
- SQLite database
- JWT authentication
- OTP email verification
- Text moderation
- Image moderation
- HTML/CSS/JavaScript frontend

## Recommended Python Version

- Python 3.10 or Python 3.11

## Project Structure

- `backend/` - API, authentication, moderation, database
- `frontend/` - UI files

## How To Run

### Backend

1. Open the `backend` folder
2. Double-click `start_backend.bat`

Or run manually:

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs at:

- `http://127.0.0.1:8000`

### Frontend

1. Open the `frontend` folder
2. Double-click `start_frontend.bat`
3. Open this in browser:

- `http://127.0.0.1:5500`

## Important Notes

- On the first backend run, Hugging Face models may download automatically. Internet may be required on first launch.
- OTP email depends on valid Gmail SMTP credentials in `backend/auth.py`
- Start backend first, then frontend

## Main Features

- Signup with OTP verification
- Login with JWT token
- Create text posts
- Create image posts
- Text and image moderation
- Clean public feed
- Search and filter posts
- Delete own posts
