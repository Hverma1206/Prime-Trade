import os
from typing import AsyncGenerator

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import PyMongoError
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = "assignment_db"
MONGO_TIMEOUT_MS = int(os.getenv("MONGO_TIMEOUT_MS", "5000"))

client: AsyncIOMotorClient | None = None
db: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> None:
    global client, db
    client = AsyncIOMotorClient(
        MONGODB_URL,
        serverSelectionTimeoutMS=MONGO_TIMEOUT_MS,
        connectTimeoutMS=MONGO_TIMEOUT_MS,
        socketTimeoutMS=MONGO_TIMEOUT_MS,
    )
    db = client[DATABASE_NAME]

    try:
        # Force immediate connectivity check instead of hanging on first operation.
        await client.admin.command("ping")
        await db.users.create_index("email", unique=True)
        await db.tasks.create_index("owner_id")
        await db.tasks.create_index("created_at")
    except PyMongoError as exc:
        raise RuntimeError(
            "MongoDB connection failed. Check MONGODB_URL, network access, and DB availability."
        ) from exc


async def close_mongo_connection() -> None:
    global client
    if client:
        client.close()


async def get_db() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable. Check MongoDB connection and backend startup logs.",
        )
    yield db
