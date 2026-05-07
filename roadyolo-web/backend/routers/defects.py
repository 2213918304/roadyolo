from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime
import shutil
import uuid
from pathlib import Path

from models.database import get_db
from models.defect import Defect, DefectType, DefectStatus, SeverityLevel
from utils.auth import get_current_user
from models.user import User

router = APIRouter(prefix="/api/defects", tags=["病害管理"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


class DefectCreate(BaseModel):
    defect_type: DefectType
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    district: Optional[str] = None
    confidence: Optional[float] = None
    image_path: Optional[str] = None
    annotated_image_path: Optional[str] = None
    detection_boxes: Optional[list] = None
    description: Optional[str] = None
    source: str = "ai_detection"
    severity: SeverityLevel = SeverityLevel.medium


class DefectUpdate(BaseModel):
    status: Optional[DefectStatus] = None
    severity: Optional[SeverityLevel] = None
    address: Optional[str] = None
    district: Optional[str] = None
    description: Optional[str] = None
    repair_notes: Optional[str] = None


def defect_to_dict(d: Defect) -> dict:
    return {
        "id": d.id,
        "defect_type": d.defect_type.value if d.defect_type else None,
        "status": d.status.value if d.status else None,
        "severity": d.severity.value if d.severity else None,
        "latitude": d.latitude,
        "longitude": d.longitude,
        "address": d.address,
        "district": d.district,
        "confidence": d.confidence,
        "image_path": f"/uploads/{Path(d.image_path).name}" if d.image_path else None,
        "annotated_image_path": f"/uploads/{Path(d.annotated_image_path).name}" if d.annotated_image_path else None,
        "detection_boxes": d.detection_boxes,
        "description": d.description,
        "source": d.source,
        "reporter_id": d.reporter_id,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
        "repaired_at": d.repaired_at.isoformat() if d.repaired_at else None,
        "repair_notes": d.repair_notes,
        "repair_image_path": f"/uploads/{Path(d.repair_image_path).name}" if d.repair_image_path else None,
    }


@router.get("")
async def list_defects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[DefectStatus] = None,
    defect_type: Optional[DefectType] = None,
    severity: Optional[SeverityLevel] = None,
    district: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Defect).order_by(desc(Defect.created_at))
    if status:
        query = query.where(Defect.status == status)
    if defect_type:
        query = query.where(Defect.defect_type == defect_type)
    if severity:
        query = query.where(Defect.severity == severity)
    if district:
        query = query.where(Defect.district == district)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    defects = result.scalars().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [defect_to_dict(d) for d in defects],
    }


@router.post("")
async def create_defect(
    req: DefectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    defect = Defect(**req.model_dump(), reporter_id=current_user.id)
    db.add(defect)
    await db.commit()
    await db.refresh(defect)
    return defect_to_dict(defect)


@router.get("/map")
async def get_defects_for_map(
    status: Optional[DefectStatus] = None,
    db: AsyncSession = Depends(get_db),
):
    """地图用，返回所有有坐标的病害"""
    query = select(Defect).where(
        Defect.latitude.isnot(None),
        Defect.longitude.isnot(None),
    )
    if status:
        query = query.where(Defect.status == status)
    result = await db.execute(query)
    defects = result.scalars().all()
    return [
        {
            "id": d.id,
            "defect_type": d.defect_type.value if d.defect_type else None,
            "status": d.status.value if d.status else None,
            "severity": d.severity.value if d.severity else None,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "address": d.address,
            "district": d.district,
            "confidence": d.confidence,
            "image_path": f"/uploads/{Path(d.image_path).name}" if d.image_path else None,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in defects
    ]


@router.get("/stats")
async def get_defect_stats(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Defect.id)))).scalar()
    pending = (await db.execute(select(func.count(Defect.id)).where(Defect.status == DefectStatus.pending))).scalar()
    repairing = (await db.execute(select(func.count(Defect.id)).where(Defect.status == DefectStatus.repairing))).scalar()
    repaired = (await db.execute(select(func.count(Defect.id)).where(Defect.status == DefectStatus.repaired))).scalar()
    verified = (await db.execute(select(func.count(Defect.id)).where(Defect.status == DefectStatus.verified))).scalar()

    type_stats = {}
    for dtype in DefectType:
        cnt = (await db.execute(select(func.count(Defect.id)).where(Defect.defect_type == dtype))).scalar()
        type_stats[dtype.value] = cnt

    severity_stats = {}
    for sev in SeverityLevel:
        cnt = (await db.execute(select(func.count(Defect.id)).where(Defect.severity == sev))).scalar()
        severity_stats[sev.value] = cnt

    return {
        "total": total,
        "pending": pending,
        "repairing": repairing,
        "repaired": repaired,
        "verified": verified,
        "by_type": type_stats,
        "by_severity": severity_stats,
    }


@router.get("/{defect_id}")
async def get_defect(
    defect_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Defect).where(Defect.id == defect_id))
    defect = result.scalar_one_or_none()
    if not defect:
        raise HTTPException(status_code=404, detail="病害记录不存在")
    return defect_to_dict(defect)


@router.patch("/{defect_id}")
async def update_defect(
    defect_id: int,
    req: DefectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Defect).where(Defect.id == defect_id))
    defect = result.scalar_one_or_none()
    if not defect:
        raise HTTPException(status_code=404, detail="病害记录不存在")
    for key, val in req.model_dump(exclude_none=True).items():
        setattr(defect, key, val)
    if req.status in (DefectStatus.repaired, DefectStatus.verified):
        defect.repaired_at = datetime.utcnow()
    await db.commit()
    await db.refresh(defect)
    return defect_to_dict(defect)


@router.post("/{defect_id}/repair-image")
async def upload_repair_image(
    defect_id: int,
    file: UploadFile = File(...),
    notes: str = Form(""),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Defect).where(Defect.id == defect_id))
    defect = result.scalar_one_or_none()
    if not defect:
        raise HTTPException(status_code=404, detail="病害记录不存在")
    ext = Path(file.filename).suffix if file.filename else ".jpg"
    filename = f"repair_{defect_id}_{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / filename
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    defect.repair_image_path = str(file_path)
    defect.repair_notes = notes
    defect.status = DefectStatus.repaired
    defect.repaired_at = datetime.utcnow()
    await db.commit()
    return {"message": "上传成功", "repair_image_path": f"/uploads/{filename}"}


@router.delete("/{defect_id}")
async def delete_defect(
    defect_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可删除")
    result = await db.execute(select(Defect).where(Defect.id == defect_id))
    defect = result.scalar_one_or_none()
    if not defect:
        raise HTTPException(status_code=404, detail="病害记录不存在")
    await db.delete(defect)
    await db.commit()
    return {"message": "删除成功"}
