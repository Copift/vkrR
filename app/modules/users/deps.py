from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.users import models, service
from app.modules.users.enums import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/users/login")
oauth2_optional_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/users/login",
    auto_error=False,
)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> models.User:
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    user = service.get_user_by_id(db, int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )
    return user


def get_optional_current_user(
    token: str | None = Depends(oauth2_optional_scheme),
    db: Session = Depends(get_db),
) -> models.User | None:
    if not token:
        return None
    user_id = decode_access_token(token)
    if not user_id:
        return None
    user = service.get_user_by_id(db, int(user_id))
    if not user or not user.is_active:
        return None
    return user


def require_admin(current_user: models.User = Depends(get_current_user)) -> models.User:
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin only")
    return current_user


def require_manager_or_admin(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    if current_user.role not in (UserRole.MANAGER.value, UserRole.ADMIN.value):
        raise HTTPException(status_code=403, detail="Manager or admin only")
    return current_user


def require_manager(current_user: models.User = Depends(get_current_user)) -> models.User:
    return require_manager_or_admin(current_user)
