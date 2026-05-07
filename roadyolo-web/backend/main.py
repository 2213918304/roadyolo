from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path

from models.database import init_db
from routers import auth, detect, defects, tasks, users, stats


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="路面病害智能监管系统 API",
    description="基于 YOLOv8x 的路面病害检测与多用户监管平台",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

uploads_dir = Path("uploads")
uploads_dir.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router)
app.include_router(detect.router)
app.include_router(defects.router)
app.include_router(tasks.router)
app.include_router(users.router)
app.include_router(stats.router)


@app.get("/")
async def root():
    return {"message": "路面病害智能监管系统 API", "docs": "/docs"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}
