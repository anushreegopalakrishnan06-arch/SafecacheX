import datetime
import secrets
from typing import Optional
from urllib.parse import urlparse
from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Tenant, User, WorkspaceCredential


def _generate_secret_key() -> str:
    return f"scx_live_{secrets.token_urlsafe(24)}"


def _generate_widget_key() -> str:
    return f"scx_pub_{secrets.token_urlsafe(18)}"


def resolve_or_create_tenant(db: Session, tenant_identifier: str) -> Tenant:
    clean = (tenant_identifier or "default-tenant").strip() or "default-tenant"
    tenant = db.query(Tenant).filter((Tenant.id == clean) | (Tenant.name == clean)).first()
    if not tenant:
        tenant = Tenant(id=clean, name=clean, description="Auto-provisioned workspace")
        db.add(tenant)
        db.flush()
    return tenant


def get_or_create_credential(db: Session, tenant_identifier: str) -> WorkspaceCredential:
    tenant = resolve_or_create_tenant(db, tenant_identifier)
    cred = db.query(WorkspaceCredential).filter(WorkspaceCredential.tenant_id == tenant.id).first()
    if not cred:
        cred = WorkspaceCredential(
            tenant_id=tenant.id,
            api_key=_generate_secret_key(),
            widget_key=_generate_widget_key(),
            allowed_origins="",
            require_api_key=False,
            is_active=True,
        )
        db.add(cred)
        db.commit()
        db.refresh(cred)
    return cred


def rotate_credential(
    db: Session,
    tenant_identifier: str,
    rotate_secret: bool = True,
    rotate_widget: bool = True,
) -> WorkspaceCredential:
    cred = get_or_create_credential(db, tenant_identifier)
    if rotate_secret:
        cred.api_key = _generate_secret_key()
    if rotate_widget:
        cred.widget_key = _generate_widget_key()
    cred.rotated_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(cred)
    return cred


def _origin_matches(request: Request, allowed_csv: str) -> bool:
    allowed = [item.strip().rstrip("/").lower() for item in (allowed_csv or "").split(",") if item.strip()]
    if not allowed or "*" in allowed:
        return True

    raw_origin = (request.headers.get("origin") or "").strip().rstrip("/").lower()
    if not raw_origin:
        referer = (request.headers.get("referer") or "").strip()
        if referer:
            parsed = urlparse(referer)
            if parsed.scheme and parsed.netloc:
                raw_origin = f"{parsed.scheme}://{parsed.netloc}".lower()

    if not raw_origin:
        return False

    return any(raw_origin == entry or raw_origin.endswith(entry.lstrip("*.")) for entry in allowed)


def verify_workspace_access(
    db: Session,
    tenant_identifier: str,
    request: Request,
    user: Optional[User] = None,
    allow_widget_key: bool = True,
    force_secret_when_admin_locked: bool = False,
) -> None:
    """
    Enforces per-workspace API Key & domain protection when `require_api_key` is enabled
    (or on sensitive write operations when `REQUIRE_ADMIN_AUTH` is active).
    - Secret `scx_live_*` key (via X-API-Key or Bearer) authorizes full workspace operations.
    - Public `scx_pub_*` widget key (via X-Widget-Key) authorizes query reads only and checks `allowed_origins`.
    """
    must_enforce_secret = bool(force_secret_when_admin_locked and settings.REQUIRE_ADMIN_AUTH)

    # Authenticated JWT user scoped to this tenant or admin
    if user and (user.role == "admin" or user.tenant_id == tenant_identifier):
        return

    tenant = db.query(Tenant).filter((Tenant.id == tenant_identifier) | (Tenant.name == tenant_identifier)).first()
    if not tenant:
        if must_enforce_secret:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Admin login or valid workspace API key required.",
            )
        return

    if user and user.tenant_id == tenant.id:
        return

    cred = db.query(WorkspaceCredential).filter(WorkspaceCredential.tenant_id == tenant.id).first()
    if not must_enforce_secret and (not cred or not cred.require_api_key):
        return

    if not cred:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required for this operation.",
        )

    if not cred.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Workspace API access is currently disabled.",
        )

    api_key = (request.headers.get("x-api-key") or "").strip()
    auth_header = (request.headers.get("authorization") or "").strip()
    if not api_key and auth_header.lower().startswith("bearer "):
        candidate_bearer = auth_header[7:].strip()
        if candidate_bearer.startswith("scx_live_"):
            api_key = candidate_bearer

    if api_key:
        if secrets.compare_digest(api_key, cred.api_key):
            return
        # Check if key belongs to a different workspace to surface clear cross-tenant rejection
        other = db.query(WorkspaceCredential).filter(WorkspaceCredential.api_key == api_key).first()
        if other:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="API key is not authorized for this workspace.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid workspace API key.",
        )

    widget_key = (request.headers.get("x-widget-key") or "").strip()
    if widget_key:
        if not allow_widget_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Public widget key cannot be used for write/admin operations.",
            )
        if secrets.compare_digest(widget_key, cred.widget_key):
            if not _origin_matches(request, cred.allowed_origins or ""):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Request origin is not in this workspace's allowed domains.",
                )
            return
        other_w = db.query(WorkspaceCredential).filter(WorkspaceCredential.widget_key == widget_key).first()
        if other_w:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Widget key does not belong to this workspace.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid widget key.",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Workspace API key required. Pass X-API-Key or Authorization: Bearer <key>.",
    )
