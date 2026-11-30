from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.database import get_db
from app.models.entities import User, Tenant
from app.schemas.auth import UserCreate, UserLogin, UserOut, Token
from app.services.gateway.auth_service import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
)

router = APIRouter()


@router.post("/register", response_model=Token, summary="Register new user and tenant")
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists
    existing = db.execute(select(User).where(User.email == user_in.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists."
        )

    # Get or create tenant
    tenant_name = user_in.tenant_name or "default-tenant"
    tenant_res = db.execute(select(Tenant).where(Tenant.name == tenant_name))
    tenant = tenant_res.scalar_one_or_none()
    if not tenant:
        tenant = Tenant(name=tenant_name, description="Organization workspace")
        db.add(tenant)
        db.flush()

    new_user = User(
        tenant_id=tenant.id,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role=user_in.role or "member",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token({"sub": new_user.id, "tenant_id": tenant.id, "role": new_user.role})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(new_user))


@router.post("/login", response_model=Token, summary="Authenticate and acquire JWT token")
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    result = db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")

    token = create_access_token({"sub": user.id, "tenant_id": user.tenant_id, "role": user.role})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut, summary="Retrieve authenticated user profile")
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)
