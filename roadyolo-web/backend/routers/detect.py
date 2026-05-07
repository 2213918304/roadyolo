from fastapi import APIRouter, UploadFile, File, WebSocket, WebSocketDisconnect, Depends, Form
from fastapi.responses import JSONResponse
from typing import Optional
import base64
import json
from services.yolo_service import detect_image_file, detect_frame_bytes
from utils.auth import get_current_user
from models.user import User

router = APIRouter(prefix="/api/detect", tags=["检测"])


@router.post("/image")
async def detect_image_endpoint(
    file: UploadFile = File(...),
    conf: float = Form(0.25),
    current_user: User = Depends(get_current_user),
):
    file_bytes = await file.read()
    result = await detect_image_file(file_bytes, file.filename or "image.jpg", conf)
    return result


@router.post("/image/guest")
async def detect_image_guest(
    file: UploadFile = File(...),
    conf: float = Form(0.25),
):
    """居民上报用，无需登录"""
    file_bytes = await file.read()
    result = await detect_image_file(file_bytes, file.filename or "image.jpg", conf)
    return result


@router.websocket("/video/ws")
async def video_detect_ws(websocket: WebSocket):
    """
    WebSocket 视频帧检测推流
    客户端发送: {"frame": "<base64_jpeg>", "conf": 0.25}
    服务端返回: {"detections": [...], "count": N, "annotated_image": "<base64_jpeg>"}
    """
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            frame_b64 = payload.get("frame", "")
            conf = float(payload.get("conf", 0.25))

            frame_bytes = base64.b64decode(frame_b64)
            result = await detect_frame_bytes(frame_bytes, conf)
            await websocket.send_text(json.dumps(result))
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011, reason=str(e))
