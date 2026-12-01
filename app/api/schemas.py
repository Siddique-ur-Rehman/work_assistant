
from pydantic import BaseModel, Field,EmailStr


class ChatIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class RenameIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)





class SignupIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)