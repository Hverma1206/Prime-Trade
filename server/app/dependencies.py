from datetime import datetime

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson.errors import InvalidId
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.database import get_db
from app.models import RoleEnum, User
from app.utils.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncIOMotorDatabase = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        object_id = ObjectId(str(user_id))
    except (InvalidId, ValueError, TypeError):
        raise credentials_exception

    user_doc = await db.users.find_one({"_id": object_id})
    if not user_doc or not user_doc.get("is_active"):
        raise credentials_exception

    user = User(
        _id=str(user_doc.get("_id")),
        email=user_doc.get("email", ""),
        hashed_password=user_doc.get("hashed_password", ""),
        role=user_doc.get("role", RoleEnum.user),
        is_active=bool(user_doc.get("is_active", True)),
        created_at=user_doc.get("created_at") or datetime.utcnow(),
    )
    return user


async def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != RoleEnum.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user
