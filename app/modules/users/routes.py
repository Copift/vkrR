import base64
import hashlib
import json
import secrets
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.modules.users.deps import get_current_user, require_admin, require_manager_or_admin
from app.modules.users import models, schemas, service
from app.modules.users.enums import UserRole
from app.core.security import create_access_token
from app.core.security import verify_password

router = APIRouter()

VK_STATE_TTL_MINUTES = 10
VK_NOT_CONFIGURED_DETAIL = (
    "VK ID не настроен. Укажите VKID_CLIENT_ID (и при необходимости VKID_CLIENT_SECRET) в .env."
)

ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _avatar_dir() -> Path:
    path = Path(settings.UPLOADS_ROOT) / "avatars"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _avatar_url_to_path(avatar_url: str) -> Optional[Path]:
    prefix = "/uploads/avatars/"
    if not avatar_url.startswith(prefix):
        return None
    filename = avatar_url[len(prefix):]
    if not filename:
        return None
    return _avatar_dir() / filename


def _detect_avatar_extension(filename: Optional[str], content_type: Optional[str]) -> str:
    suffix = (Path(filename).suffix or "").lower() if filename else ""
    if suffix in ALLOWED_AVATAR_EXTENSIONS:
        return suffix
    by_type = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    mapped = by_type.get((content_type or "").lower())
    if mapped:
        return mapped
    raise HTTPException(status_code=400, detail="Unsupported avatar format")


def _vk_redirect_uri() -> str:
    if settings.VKID_REDIRECT_URI:
        return settings.VKID_REDIRECT_URI
    return f"{settings.FRONTEND_URL.rstrip('/')}/auth/vk/callback"


def _require_vk_config() -> None:
    if not settings.VKID_CLIENT_ID:
        raise HTTPException(status_code=503, detail=VK_NOT_CONFIGURED_DETAIL)


def _vk_is_configured() -> bool:
    return bool(settings.VKID_CLIENT_ID)


def _base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _build_vk_state(code_verifier: str) -> str:
    payload = {
        "cv": code_verifier,
        "nonce": secrets.token_urlsafe(16),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=VK_STATE_TTL_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def _decode_vk_state(state_token: str) -> str:
    try:
        payload = jwt.decode(
            state_token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        code_verifier = payload.get("cv")
        if not code_verifier:
            raise HTTPException(status_code=400, detail="Invalid VK auth state")
        return str(code_verifier)
    except JWTError:
        raise HTTPException(status_code=400, detail="Invalid VK auth state")


def _post_form(url: str, payload: dict[str, str]) -> dict:
    body = urlencode(payload).encode("utf-8")
    req = Request(
        url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        raise HTTPException(status_code=400, detail=f"VK request failed: {detail or e.reason}")
    except URLError as e:
        raise HTTPException(status_code=502, detail=f"VK is unavailable: {e.reason}")


def _vk_token_exchange(code: str, state: str, code_verifier: str, device_id: Optional[str]) -> dict:
    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": str(settings.VKID_CLIENT_ID),
        "redirect_uri": _vk_redirect_uri(),
        "code_verifier": code_verifier,
        "state": state,
        "v": settings.VKID_API_VERSION,
    }
    if settings.VKID_CLIENT_SECRET:
        payload["client_secret"] = settings.VKID_CLIENT_SECRET
    if device_id:
        payload["device_id"] = device_id
    return _post_form(settings.VKID_TOKEN_URL, payload)


def _vk_user_info(access_token: str) -> dict:
    payload = {
        "access_token": access_token,
        "client_id": str(settings.VKID_CLIENT_ID),
    }
    data = _post_form(settings.VKID_USER_INFO_URL, payload)
    user_data = data.get("user") if isinstance(data, dict) else None
    if isinstance(user_data, dict):
        return user_data
    if isinstance(data, dict):
        return data
    raise HTTPException(status_code=400, detail="Invalid VK user info response")


def _pick_first_non_empty(
    sources: list[dict],
    keys: tuple[str, ...],
) -> Optional[str]:
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in keys:
            value = source.get(key)
            if isinstance(value, str):
                value = value.strip()
                if value:
                    return value
            elif value is not None:
                return str(value)
    return None


def _vk_profile_sources(payload: dict) -> list[dict]:
    sources: list[dict] = [payload]
    for key in ("user", "profile", "result", "response", "account"):
        value = payload.get(key)
        if isinstance(value, dict):
            sources.append(value)
            nested_user = value.get("user")
            if isinstance(nested_user, dict):
                sources.append(nested_user)
    return sources


def _extract_vk_identity(payload: dict) -> dict[str, Optional[str]]:
    sources = _vk_profile_sources(payload)
    vk_user_id = _pick_first_non_empty(sources, ("user_id", "id", "sub", "uid"))
    email = _pick_first_non_empty(sources, ("email", "mail"))
    first_name = _pick_first_non_empty(
        sources,
        ("first_name", "firstName", "given_name", "givenName"),
    )
    last_name = _pick_first_non_empty(
        sources,
        ("last_name", "lastName", "family_name", "familyName"),
    )
    full_name = _pick_first_non_empty(
        sources,
        ("name", "full_name", "fullName", "display_name", "displayName"),
    )
    if not full_name:
        full_name = " ".join([x for x in [first_name, last_name] if x]).strip() or None
    avatar_url = _pick_first_non_empty(
        sources,
        ("avatar", "avatar_url", "picture", "photo", "photo_200", "photo_100"),
    )
    phone = _pick_first_non_empty(
        sources,
        ("phone", "phone_number", "phoneNumber", "mobile_phone", "mobilePhone"),
    )
    return {
        "vk_user_id": vk_user_id,
        "email": email,
        "full_name": full_name,
        "avatar_url": avatar_url,
        "phone": phone,
    }


def _authorize_local_user_from_vk(access_token: str, db: Session) -> schemas.Token:
    vk_user = _vk_user_info(str(access_token))
    identity = _extract_vk_identity(vk_user)
    vk_user_id = identity["vk_user_id"]
    if not vk_user_id:
        raise HTTPException(status_code=400, detail="VK user id was not returned")

    try:
        user = service.create_or_update_vk_user(
            db,
            vk_user_id=str(vk_user_id),
            email=identity["email"],
            full_name=identity["full_name"],
            avatar_url=identity["avatar_url"],
            phone=identity["phone"],
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    local_token = create_access_token(str(user.id))
    return schemas.Token(access_token=local_token, token_type="bearer")


@router.post("/register", response_model=schemas.UserOut)
def register_user(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = service.create_user(db, user_in)
    return user


@router.post("/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    existing = service.get_user_by_email(db, form_data.username)
    if existing and not existing.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )
    user = service.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    access_token = create_access_token(str(user.id))
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/auth/vk/start", response_model=schemas.VKAuthStartOut)
def vk_auth_start():
    _require_vk_config()

    code_verifier = secrets.token_urlsafe(64)
    code_challenge = _base64url(hashlib.sha256(code_verifier.encode("utf-8")).digest())
    state_token = _build_vk_state(code_verifier)
    params = {
        "response_type": "code",
        "client_id": str(settings.VKID_CLIENT_ID),
        "redirect_uri": _vk_redirect_uri(),
        "scope": settings.VKID_SCOPES,
        "state": state_token,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    auth_url = f"{settings.VKID_AUTH_URL}?{urlencode(params)}"
    return {"auth_url": auth_url, "state": state_token}


@router.get("/auth/vk/status")
def vk_auth_status():
    enabled = _vk_is_configured()
    return {
        "enabled": enabled,
        "reason": None if enabled else VK_NOT_CONFIGURED_DETAIL,
        "redirect_uri": _vk_redirect_uri(),
    }


@router.post("/auth/vk/callback", response_model=schemas.Token)
def vk_auth_callback(body: schemas.VKAuthCodeIn, db: Session = Depends(get_db)):
    _require_vk_config()
    code_verifier = _decode_vk_state(body.state)
    token_data = _vk_token_exchange(
        code=body.code,
        state=body.state,
        code_verifier=code_verifier,
        device_id=body.device_id,
    )
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="VK did not return access token")
    return _authorize_local_user_from_vk(str(access_token), db)


@router.post("/auth/vk/token", response_model=schemas.Token)
def vk_auth_with_access_token(
    body: schemas.VKAccessTokenIn,
    db: Session = Depends(get_db),
):
    _require_vk_config()
    return _authorize_local_user_from_vk(body.access_token, db)


@router.get("/me", response_model=schemas.UserOut)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user


@router.patch("/me/profile", response_model=schemas.UserOut)
def update_me_profile(
    profile_in: schemas.UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    updated = service.update_profile(db, current_user, profile_in)
    return updated


@router.post("/me/avatar", response_model=schemas.UserOut)
async def upload_me_avatar(
    avatar: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    max_size = max(1, int(settings.AVATAR_MAX_MB)) * 1024 * 1024
    content = await avatar.read()
    if not content:
        raise HTTPException(status_code=400, detail="Avatar file is empty")
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"Avatar is too large (max {settings.AVATAR_MAX_MB} MB)",
        )
    if not (avatar.content_type or "").lower().startswith("image/"):
        raise HTTPException(status_code=400, detail="Avatar must be an image")

    extension = _detect_avatar_extension(avatar.filename, avatar.content_type)
    file_name = f"user_{current_user.id}_{uuid4().hex}{extension}"
    save_path = _avatar_dir() / file_name
    save_path.write_bytes(content)

    if current_user.avatar_url:
        previous = _avatar_url_to_path(current_user.avatar_url)
        if previous and previous.exists():
            try:
                previous.unlink()
            except OSError:
                pass

    updated = service.update_profile(
        db,
        current_user,
        schemas.UserProfileUpdate(avatar_url=f"/uploads/avatars/{file_name}"),
    )
    return updated


@router.post("/me/password")
def change_me_password(
    body: schemas.ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if not verify_password(body.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    service.change_password(db, current_user, body.new_password)
    return {"status": "ok"}


@router.get("/me/stats", response_model=schemas.ProfileStatsOut)
def my_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    attended_count, total_spent = service.get_profile_stats(db, current_user.id)
    return {"attended_count": attended_count, "total_spent": total_spent}


@router.get("/directory", response_model=schemas.UserList)
def users_directory(
    q: Optional[str] = None,
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    users, total = service.list_users(
        db,
        q=q,
        role=role.value if role else None,
        is_active=is_active,
        exclude_admin=current_user.role == UserRole.MANAGER.value,
        skip=skip,
        limit=limit,
    )
    return {"items": users, "total": total}


@router.patch("/manager/users/{user_id}/active", response_model=schemas.UserOut)
def manager_update_active(
    user_id: int,
    body: schemas.UserActiveUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_manager_or_admin),
):
    target = service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot block yourself")
    if current_user.role == UserRole.MANAGER.value:
        if target.role == UserRole.ADMIN.value:
            raise HTTPException(status_code=403, detail="Manager cannot change admin status")
        if not service.manager_can_moderate_user(
            db,
            manager_id=current_user.id,
            target_user_id=target.id,
        ):
            raise HTTPException(
                status_code=403,
                detail="Manager can block only users related to their events",
            )
    updated = service.update_active(db, target, body.is_active)
    service.add_audit_log(
        db,
        actor_user_id=current_user.id,
        target_user_id=target.id,
        action="manager_update_active",
        details=f"is_active={body.is_active}",
    )
    return updated


@router.post("/ratings", response_model=schemas.UserRatingOut)
def create_or_update_rating(
    body: schemas.UserRatingCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    target = service.get_user_by_id(db, body.target_user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        rating = service.create_or_update_user_rating(
            db,
            rater=current_user,
            target=target,
            score=body.score,
            comment=body.comment,
        )
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))

    service.add_audit_log(
        db,
        actor_user_id=current_user.id,
        target_user_id=target.id,
        action="rate_user",
        details=f"score={body.score}",
    )
    return rating


@router.get("/admin/users", response_model=schemas.UserList)
def admin_list_users(
    q: Optional[str] = None,
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    users, total = service.list_users(
        db,
        q=q,
        role=role.value if role else None,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    return {"items": users, "total": total}


@router.patch("/admin/users/{user_id}/role", response_model=schemas.UserOut)
def admin_update_role(
    user_id: int,
    body: schemas.UserRoleUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    user = service.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updated = service.update_role(db, user, body.role.value)
    service.add_audit_log(
        db,
        actor_user_id=admin.id,
        target_user_id=user.id,
        action="update_role",
        details=f"role={body.role.value}",
    )
    return updated


@router.patch("/admin/users/{user_id}/active", response_model=schemas.UserOut)
def admin_update_active(
    user_id: int,
    body: schemas.UserActiveUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    user = service.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updated = service.update_active(db, user, body.is_active)
    service.add_audit_log(
        db,
        actor_user_id=admin.id,
        target_user_id=user.id,
        action="update_active",
        details=f"is_active={body.is_active}",
    )
    return updated


@router.get("/admin/audit", response_model=schemas.AuditLogList)
def admin_audit_logs(
    action: Optional[str] = None,
    q: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    items, total = service.list_audit_logs(
        db,
        action=action,
        q=q,
        skip=skip,
        limit=limit,
    )
    return {"items": items, "total": total}
