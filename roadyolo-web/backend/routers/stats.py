from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from models.database import get_db
from models.defect import Defect, DefectType, DefectStatus
from models.task import Task, TaskStatus

router = APIRouter(prefix="/api/stats", tags=["统计"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Defect.id)))).scalar()
    today = datetime.utcnow().date()
    today_new = (await db.execute(
        select(func.count(Defect.id)).where(func.date(Defect.created_at) == today)
    )).scalar()
    pending = (await db.execute(
        select(func.count(Defect.id)).where(Defect.status == DefectStatus.pending)
    )).scalar()
    repaired = (await db.execute(
        select(func.count(Defect.id)).where(Defect.status.in_([DefectStatus.repaired, DefectStatus.verified]))
    )).scalar()
    critical = (await db.execute(
        select(func.count(Defect.id)).where(
            Defect.status == DefectStatus.pending,
            Defect.severity == "critical"
        )
    )).scalar()
    active_tasks = (await db.execute(
        select(func.count(Task.id)).where(Task.status.in_([TaskStatus.pending, TaskStatus.in_progress]))
    )).scalar()

    return {
        "total": total,
        "today_new": today_new,
        "pending": pending,
        "repaired": repaired,
        "critical": critical,
        "active_tasks": active_tasks,
    }


@router.get("/trend")
async def get_trend(days: int = Query(7, ge=1, le=30), db: AsyncSession = Depends(get_db)):
    result = []
    for i in range(days - 1, -1, -1):
        day = (datetime.utcnow() - timedelta(days=i)).date()
        count = (await db.execute(
            select(func.count(Defect.id)).where(func.date(Defect.created_at) == day)
        )).scalar()
        result.append({"date": str(day), "count": count})
    return result


@router.get("/by-type")
async def get_by_type(db: AsyncSession = Depends(get_db)):
    result = []
    for dtype in DefectType:
        count = (await db.execute(
            select(func.count(Defect.id)).where(Defect.defect_type == dtype)
        )).scalar()
        result.append({"type": dtype.value, "count": count})
    return result


@router.get("/by-district")
async def get_by_district(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Defect.district, func.count(Defect.id).label("count"))
        .where(Defect.district.isnot(None))
        .group_by(Defect.district)
        .order_by(func.count(Defect.id).desc())
    )
    rows = result.all()
    return [{"district": r[0], "count": r[1]} for r in rows]


@router.get("/repair-efficiency")
async def get_repair_efficiency(db: AsyncSession = Depends(get_db)):
    repaired = (await db.execute(
        select(Defect).where(
            Defect.repaired_at.isnot(None),
            Defect.created_at.isnot(None)
        ).limit(200)
    )).scalars().all()

    if not repaired:
        return {"avg_hours": 0, "total_repaired": 0}

    total_hours = sum(
        (d.repaired_at - d.created_at).total_seconds() / 3600
        for d in repaired
        if d.repaired_at and d.created_at
    )
    return {
        "avg_hours": round(total_hours / len(repaired), 1),
        "total_repaired": len(repaired),
    }
