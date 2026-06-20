from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class UserSchema(BaseModel):
    username: str

    model_config = ConfigDict(from_attributes=True)

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str


class PostBase(BaseModel):
    text: str

class PostCreate(PostBase):
    pass

class Post(PostBase):
    id: int
    image_path: Optional[str]
    created_at: datetime
    author: UserSchema
    is_flagged: bool
    flag_reasons: Optional[str]

    model_config = ConfigDict(from_attributes=True)
