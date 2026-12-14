from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User
from ..ratelimit import auth_limiter
from ..schemas import Credentials
from ..security import hash_password, verify_password, create_token, current_user

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(auth_limiter)])


@router.post("/register", status_code=201)
def register(c: Credentials, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == c.username.lower()).first():
        raise HTTPException(409, "Username already taken")
    u = User(username=c.username.lower(), password_hash=hash_password(c.password), role="user")  # role is never client-controlled
    db.add(u); db.commit(); db.refresh(u)
    return {"token": create_token(u), "user": {"id": u.id, "username": u.username, "role": u.role}}


@router.post("/login")
def login(c: Credentials, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.username == c.username.lower()).first()
    if not u or not verify_password(c.password, u.password_hash):
        raise HTTPException(401, "Invalid username or password")
    return {"token": create_token(u), "user": {"id": u.id, "username": u.username, "role": u.role}}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return {"id": u.id, "username": u.username, "role": u.role}
