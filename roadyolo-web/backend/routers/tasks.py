from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

from models.database import get_db
from models.task import Task, TaskType, TaskStatus
from models.defect import Defect, DefectStatus
from utils.auth import get_current_user, get_current_admin
from models.user import User

router = APIRouter(prefix="/api/tasks", tags=["任务工单"])


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    task_type: TaskType = TaskType.repair
    defect_id: Optional[int] = None
    assignee_id: Optional[int] = None
    district: Optional[str] = None
    deadline: Optional[datetime] = None
    route_points: Optional[list] = None


class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    completion_notes: Optional[str] = None


def task_to_dict(t: Task) -> dict:
    return {
        "id": t.id,
        "title": t.title,
        "description": t.description,
        "task_type": t.task_type.value if t.task_type else None,
        "status": t.status.value if t.status else None,
        "defect_id": t.defect_id,
        "creator_id": t.creator_id,
        "assignee_id": t.assignee_id,
        "district": t.district,
        "deadline": t.deadline.isoformat() if t.deadline else None,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "completion_notes": t.completion_notes,
        "route_points": t.route_points,
        "created_at": t.created_at.isoformat() if t.created_at else None,
    }


@router.get("")
async def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[TaskStatus] = None,
    task_type: Optional[TaskType] = None,
    assignee_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Task).order_by(desc(Task.created_at))
    if current_user.role.value in ("inspector", "worker"):
        query = query.where(Task.assignee_id == current_user.id)
    if status:
        query = query.where(Task.status == status)
    if task_type:
        query = query.where(Task.task_type == task_type)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    result = await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    tasks = result.scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "items": [task_to_dict(t) for t in tasks]}


@router.post("")
async def create_task(
    req: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = Task(**req.model_dump(), creator_id=current_user.id)
    db.add(task)
    if req.defect_id:
        result = await db.execute(select(Defect).where(Defect.id == req.defect_id))
        defect = result.scalar_one_or_none()
        if defect:
            defect.status = DefectStatus.assigned
    await db.commit()
    await db.refresh(task)
    return task_to_dict(task)


@router.get("/{task_id}")
async def get_task(task_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task_to_dict(task)


@router.patch("/{task_id}")
async def update_task(
    task_id: int,
    req: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    for key, val in req.model_dump(exclude_none=True).items():
        setattr(task, key, val)
    if req.status == TaskStatus.completed:
        task.completed_at = datetime.utcnow()
        if task.defect_id:
            defect_result = await db.execute(select(Defect).where(Defect.id == task.defect_id))
            defect = defect_result.scalar_one_or_none()
            if defect:
                defect.status = DefectStatus.repaired
                defect.repaired_at = datetime.utcnow()
    await db.commit()
    await db.refresh(task)
    return task_to_dict(task)
