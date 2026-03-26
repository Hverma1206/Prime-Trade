from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.models import RoleEnum, User
from app.schemas import Token, UserCreate, UserResponse
from app.utils.security import create_access_token, get_password_hash, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])
user_router = APIRouter(prefix="/users", tags=["Users"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"description": "Email already registered"}},
)
async def register_user(payload: UserCreate, db: AsyncIOMotorDatabase = Depends(get_db)) -> dict:
    existing_user = await db.users.find_one({"email": payload.email.lower()})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_count = await db.users.count_documents({})
    assigned_role = RoleEnum.admin if user_count == 0 else RoleEnum.user

    new_user = {
        "email": payload.email.lower(),
        "hashed_password": get_password_hash(payload.password),
        "role": assigned_role.value,
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    result = await db.users.insert_one(new_user)
    new_user["_id"] = result.inserted_id

    return {
        "id": str(result.inserted_id),
        "email": new_user["email"],
        "role": new_user["role"],
        "is_active": new_user["is_active"],
        "created_at": new_user.get("created_at"),
    }


@router.post(
    "/login",
    response_model=Token,
    responses={401: {"description": "Invalid credentials"}},
)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncIOMotorDatabase = Depends(get_db)
) -> Token:
    user = await db.users.find_one({"email": form_data.username.lower()})
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        data={"sub": str(user["_id"]), "role": user["role"]},
        expires_delta=timedelta(minutes=60),
    )
    return Token(access_token=token)


@user_router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
    }


@user_router.get("", response_model=list[UserResponse])
async def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_admin),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> list[dict]:
    users = await db.users.find().skip(skip).limit(limit).to_list(length=limit)
    return [
        {
            "id": str(user["_id"]),
            "email": user["email"],
            "role": user["role"],
            "is_active": user["is_active"],
            "created_at": user.get("created_at") or datetime.utcnow(),
        }
        for user in users
    ]
