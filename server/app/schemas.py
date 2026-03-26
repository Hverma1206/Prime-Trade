from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import RoleEnum, TaskStatus


class ErrorResponse(BaseModel):
	detail: str


class Token(BaseModel):
	access_token: str
	token_type: str = "bearer"


class TokenData(BaseModel):
	sub: str | None = None
	role: RoleEnum | None = None


class UserBase(BaseModel):
	email: EmailStr


class UserCreate(UserBase):
	password: str = Field(min_length=8, max_length=128)


class UserResponse(UserBase):
	model_config = ConfigDict(from_attributes=True)

	id: int
	role: RoleEnum
	is_active: bool
	created_at: datetime


class TaskBase(BaseModel):
	title: str = Field(min_length=1, max_length=120)
	description: str | None = Field(default=None, max_length=2000)


class TaskCreate(TaskBase):
	pass


class TaskUpdate(BaseModel):
	title: str | None = Field(default=None, min_length=1, max_length=120)
	description: str | None = Field(default=None, max_length=2000)
	status: TaskStatus | None = None


class TaskResponse(TaskBase):
	model_config = ConfigDict(from_attributes=True)

	id: int
	status: TaskStatus
	owner_id: int
	created_at: datetime
	updated_at: datetime


class PaginatedTasks(BaseModel):
	total: int
	items: list[TaskResponse]
