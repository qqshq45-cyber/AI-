from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas import LoginRequest, RegisterRequest, AuthResponse
from app.services import auth_service

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/login", response_model=AuthResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = auth_service.get_user_by_username(db, req.username)
    if not user or not auth_service.verify_password(req.password, user.password_hash):
        return AuthResponse(code=400, msg="用户名或密码错误")
    token = auth_service.create_token(user.id)
    return AuthResponse(data={"user_id": user.id, "token": token})


@router.post("/register", response_model=AuthResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    existing = auth_service.get_user_by_username(db, req.username)
    if existing:
        return AuthResponse(code=400, msg="用户名已存在")
    user = auth_service.create_user(db, req.username, req.password)
    token = auth_service.create_token(user.id)
    return AuthResponse(data={"user_id": user.id, "token": token})
