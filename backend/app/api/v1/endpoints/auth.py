from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.core.config import settings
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


@router.get("/status", summary="Check whether admin auth is active and an admin account exists")
def auth_status(db: Session = Depends(get_db)):
    admin_count = (
        db.query(func.count(User.id))
        .filter(User.role == "admin", User.is_active == True)
        .scalar()
        or 0
    )
    return {
        "admin_auth_required": settings.REQUIRE_ADMIN_AUTH,
        "has_admin": admin_count > 0,
    }


@router.post("/setup", response_model=Token, summary="Initialize the first administrator account")
def setup_first_admin(user_in: UserCreate, db: Session = Depends(get_db)):
    admin_count = (
        db.query(func.count(User.id))
        .filter(User.role == "admin", User.is_active == True)
        .scalar()
        or 0
    )
    if admin_count > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An administrator account already exists. Please sign in.",
        )

    existing_email = db.execute(select(User).where(User.email == user_in.email)).scalar_one_or_none()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    tenant_name = user_in.tenant_name or "default-tenant"
    tenant = db.execute(select(Tenant).where(Tenant.name == tenant_name)).scalar_one_or_none()
    if not tenant:
        tenant = Tenant(id=tenant_name, name=tenant_name, description="Administrator default workspace")
        db.add(tenant)
        db.flush()

    admin_user = User(
        tenant_id=tenant.id,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role="admin",
    )
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)

    token = create_access_token({"sub": admin_user.id, "tenant_id": tenant.id, "role": "admin"})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(admin_user))


@router.post("/register", response_model=Token, summary="Register new member user and workspace")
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

    # Never grant admin role via public self-registration
    new_user = User(
        tenant_id=tenant.id,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role="member",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token({"sub": new_user.id, "tenant_id": tenant.id, "role": "member"})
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
