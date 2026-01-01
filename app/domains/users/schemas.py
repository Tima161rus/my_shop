from pydantic import UUID7, BaseModel, EmailStr, field_validator, Field, ConfigDict, Secret
from typing import Optional
import re
from datetime import datetime


class UserRead(BaseModel):
    uid: UUID7
    email: EmailStr
    phone: Optional[str] = None
    password: Secret[str]
    is_active: bool
    registration_date: datetime
    last_login: Optional[datetime] = None
    role: str
    updated_at: datetime
    is_verified: bool
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    external_id: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    password: str = Field(min_length=8)
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    external_id: Optional[str] = None
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v: str):
        if v is None:
            return v
        if v.startswith('+') and len(v) >= 10:
            return v
        raise ValueError('Phone number must start with + and be at least 10 characters long')
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$', v):
            return v
        raise ValueError('Пароль должен содержать минимум 8 символов, цифры, маленькие и заглавные буквы')


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v: str): 
        if v is None:
            return v
        if v.startswith('+') and len(v) >= 10:
            return v
        raise ValueError('Phone number must start with + and be at least 10 characters long')


class UserChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)
    
    @field_validator('new_password')
    @classmethod
    def validate_password(cls, v):
        if re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,}$', v):
            return v
        raise ValueError('Пароль должен содержать минимум 8 символов, цифры, маленькие и заглавные буквы')


class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    user_id: str