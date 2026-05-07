"""
数据库初始化脚本

用法:
  python seed.py              # 正式模式：只创建管理员账号（如不存在）
  python seed.py --demo       # 演示模式：写入100条大连mock数据
  python seed.py --reset      # 清空所有数据后重新初始化（正式模式）
  python seed.py --reset --demo  # 清空后写入演示数据
"""
import asyncio
import sys
import random
from datetime import datetime, timedelta
from sqlalchemy import text, select, delete
from models.database import init_db, AsyncSessionLocal
from models.user import User, UserRole
from models.defect import Defect, DefectType, DefectStatus, SeverityLevel
from models.task import Task, TaskType, TaskStatus
from utils.auth import get_password_hash

# ── 大连市数据 ────────────────────────────────────────────
DISTRICTS = ["中山区", "西岗区", "沙河口区", "甘井子区", "旅顺口区", "金州区", "普兰店区"]

BASE_LAT = 38.914
BASE_LNG = 121.614

SAMPLE_ADDRESSES = [
    "中山路与人民路交叉口",
    "五四路靠近大连火车站",
    "解放路与民主广场附近",
    "黄河路与长江路交叉口",
    "高尔基路沙河口段",
    "星海广场滨海路",
    "甘井子大道与凌水路交叉口",
    "金州区金石路",
    "旅顺南路靠近旅顺口区",
    "开发区金马路与黄浦路交叉口",
]

DEFECT_TYPES = list(DefectType)

SEVERITY_MAP = {
    DefectType.pothole: SeverityLevel.critical,
    DefectType.alligator_crack: SeverityLevel.high,
    DefectType.transverse_crack: SeverityLevel.medium,
    DefectType.longitudinal_crack: SeverityLevel.medium,
    DefectType.transverse_patch: SeverityLevel.low,
    DefectType.longitudinal_patch: SeverityLevel.low,
    DefectType.manhole_cover: SeverityLevel.low,
}

# ── 基础账号（正式模式也需要） ────────────────────────────
BASE_USERS = [
    dict(username="admin",      password="admin123", full_name="系统管理员", role=UserRole.admin,     district="全市"),
    dict(username="inspector1", password="123456",   full_name="巡查员张明", role=UserRole.inspector, district="中山区"),
    dict(username="inspector2", password="123456",   full_name="巡查员李华", role=UserRole.inspector, district="沙河口区"),
    dict(username="worker1",    password="123456",   full_name="维修工王强", role=UserRole.worker,    district="中山区"),
    dict(username="worker2",    password="123456",   full_name="维修工陈伟", role=UserRole.worker,    district="沙河口区"),
]


async def clear_all(db):
    """清空业务数据表（保留表结构）"""
    await db.execute(delete(Task))
    await db.execute(delete(Defect))
    await db.execute(delete(User))
    await db.commit()
    print("🗑️  已清空所有数据")


async def create_base_users(db) -> list[User]:
    """创建基础账号，已存在则跳过"""
    created = []
    for u in BASE_USERS:
        exists = (await db.execute(select(User).where(User.username == u["username"]))).scalar_one_or_none()
        if not exists:
            user = User(
                username=u["username"],
                hashed_password=get_password_hash(u["password"]),
                full_name=u["full_name"],
                role=u["role"],
                district=u.get("district"),
                is_active=True,
            )
            db.add(user)
            created.append(user)
    await db.flush()

    # 查回所有用户（含已存在的）
    all_users = (await db.execute(select(User))).scalars().all()
    return list(all_users)


async def insert_demo_data(db, users: list[User]):
    """写入 100 条大连演示病害 + 30 条工单"""
    statuses = (
        [DefectStatus.pending] * 40 +
        [DefectStatus.assigned] * 20 +
        [DefectStatus.repairing] * 15 +
        [DefectStatus.repaired] * 15 +
        [DefectStatus.verified] * 10
    )
    random.shuffle(statuses)

    admin = next((u for u in users if u.role == UserRole.admin), users[0])
    inspectors = [u for u in users if u.role == UserRole.inspector]
    workers = [u for u in users if u.role == UserRole.worker]

    defects = []
    for i in range(100):
        dtype = random.choice(DEFECT_TYPES)
        status = statuses[i]
        lat = round(BASE_LAT + random.uniform(-0.15, 0.15), 6)
        lng = round(BASE_LNG + random.uniform(-0.20, 0.20), 6)
        days_ago = random.randint(0, 90)
        created = datetime.utcnow() - timedelta(days=days_ago, hours=random.randint(0, 23))
        repaired_at = created + timedelta(hours=random.randint(2, 72)) if status in (DefectStatus.repaired, DefectStatus.verified) else None

        defect = Defect(
            defect_type=dtype,
            status=status,
            severity=SEVERITY_MAP.get(dtype, SeverityLevel.medium),
            latitude=lat,
            longitude=lng,
            address=random.choice(SAMPLE_ADDRESSES),
            district=random.choice(DISTRICTS),
            confidence=round(random.uniform(0.45, 0.98), 4),
            description=f"第{i+1}条检测记录，类型：{dtype.value}，位于大连市",
            source=random.choice(["ai_detection", "manual", "resident_report"]),
            reporter_id=random.choice(inspectors).id if inspectors else admin.id,
            created_at=created,
            repaired_at=repaired_at,
        )
        db.add(defect)
        defects.append(defect)

    await db.flush()

    for i, defect in enumerate(defects[:30]):
        worker = workers[i % len(workers)] if workers else admin
        task = Task(
            title=f"修复工单 #{i+1} - {defect.defect_type.value}",
            description=f"请前往 {defect.address} 处理病害",
            task_type=TaskType.repair,
            defect_id=defect.id,
            creator_id=admin.id,
            assignee_id=worker.id,
            district=defect.district,
            status=TaskStatus.completed if defect.status in (DefectStatus.repaired, DefectStatus.verified) else TaskStatus.in_progress,
            created_at=defect.created_at + timedelta(hours=1),
            completed_at=defect.repaired_at,
        )
        db.add(task)

    print(f"📊 已写入 100 条病害记录、30 条工单（大连市数据）")


async def main(demo_mode: bool, reset: bool):
    await init_db()
    async with AsyncSessionLocal() as db:

        if reset:
            await clear_all(db)

        users = await create_base_users(db)

        if demo_mode:
            # 检查是否已有病害数据
            existing = (await db.execute(select(Defect))).first()
            if existing and not reset:
                print("⚠️  已有病害数据，跳过演示数据写入（使用 --reset 强制清空）")
            else:
                await insert_demo_data(db, users)

        await db.commit()

        print()
        print("=" * 50)
        if demo_mode:
            print("✅ 演示模式初始化完成（大连市数据）")
        else:
            print("✅ 正式模式初始化完成（仅基础账号）")
        print("=" * 50)
        print("  管理员:  admin      / admin123")
        print("  巡查员:  inspector1 / 123456")
        print("  维修工:  worker1    / 123456")
        print("=" * 50)
        if not demo_mode:
            print("  ℹ️  正式模式：病害数据将由真实检测/上报产生")
            print("  ℹ️  如需演示数据请运行: python seed.py --demo")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="路面病害系统数据库初始化")
    parser.add_argument("--demo",         action="store_true", help="写入演示数据")
    parser.add_argument("--reset",        action="store_true", help="清空数据后重新初始化")
    parser.add_argument("--yes",          action="store_true", help="跳过 --reset 确认提示")
    parser.add_argument("--admin-user",   default="",  help="管理员用户名（覆盖默认 admin）")
    parser.add_argument("--admin-pass",   default="",  help="管理员密码（覆盖默认 admin123）")
    parser.add_argument("--admin-name",   default="",  help="管理员姓名（覆盖默认 系统管理员）")
    pa = parser.parse_args()

    # 动态覆盖管理员信息
    if pa.admin_user:
        BASE_USERS[0]["username"] = pa.admin_user
    if pa.admin_pass:
        BASE_USERS[0]["password"] = pa.admin_pass
    if pa.admin_name:
        BASE_USERS[0]["full_name"] = pa.admin_name

    if pa.reset and not pa.yes:
        confirm = input("⚠️  --reset 将清空所有数据，确认？(y/N): ").strip().lower()
        if confirm != "y":
            print("已取消")
            sys.exit(0)

    asyncio.run(main(demo_mode=pa.demo, reset=pa.reset))
