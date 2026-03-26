from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.database import get_db
from app.dependencies import get_current_user
from app.models import RoleEnum, Task, User
from app.schemas import PaginatedTasks, TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])


async def _get_task_or_404(task_id: str, db: AsyncIOMotorDatabase) -> dict:
    try:
        task = await db.tasks.find_one({"_id": ObjectId(task_id)})
    except Exception:
        task = None
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    new_task = {
        "title": payload.title.strip(),
        "description": payload.description,
        "status": "pending",
        "owner_id": current_user.id,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    result = await db.tasks.insert_one(new_task)
    new_task["_id"] = result.inserted_id

    return {
        "id": str(result.inserted_id),
        "title": new_task["title"],
        "description": new_task["description"],
        "status": new_task["status"],
        "owner_id": new_task["owner_id"],
        "created_at": new_task.get("created_at"),
        "updated_at": new_task.get("updated_at"),
    }


@router.get("", response_model=PaginatedTasks)
async def list_tasks(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    query = {} if current_user.role == RoleEnum.admin else {"owner_id": current_user.id}
    
    total = await db.tasks.count_documents(query)
    items = await db.tasks.find(query).sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
    
    return {
        "total": total,
        "items": [
            {
                "id": str(task["_id"]),
                "title": task["title"],
                "description": task.get("description"),
                "status": task.get("status"),
                "owner_id": task["owner_id"],
                "created_at": task.get("created_at") or datetime.utcnow(),
                "updated_at": task.get("updated_at") or task.get("created_at") or datetime.utcnow(),
            }
            for task in items
        ],
    }


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    task = await _get_task_or_404(task_id, db)
    if current_user.role != RoleEnum.admin and task["owner_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to access this task")
    
    return {
        "id": str(task["_id"]),
        "title": task["title"],
        "description": task.get("description"),
        "status": task.get("status"),
        "owner_id": task["owner_id"],
        "created_at": task.get("created_at") or datetime.utcnow(),
        "updated_at": task.get("updated_at") or task.get("created_at") or datetime.utcnow(),
    }


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    task = await _get_task_or_404(task_id, db)
    if current_user.role != RoleEnum.admin and task["owner_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to update this task")

    update_data = payload.model_dump(exclude_unset=True)
    if "title" in update_data and isinstance(update_data["title"], str):
        update_data["title"] = update_data["title"].strip()
    update_data["updated_at"] = datetime.utcnow()

    await db.tasks.update_one({"_id": ObjectId(task_id)}, {"$set": update_data})
    updated_task = await db.tasks.find_one({"_id": ObjectId(task_id)})

    return {
        "id": str(updated_task["_id"]),
        "title": updated_task["title"],
        "description": updated_task.get("description"),
        "status": updated_task.get("status"),
        "owner_id": updated_task["owner_id"],
        "created_at": updated_task.get("created_at") or datetime.utcnow(),
        "updated_at": updated_task.get("updated_at") or updated_task.get("created_at") or datetime.utcnow(),
    }


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    task = await _get_task_or_404(task_id, db)
    if current_user.role != RoleEnum.admin and task["owner_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed to delete this task")

    await db.tasks.delete_one({"_id": ObjectId(task_id)})
