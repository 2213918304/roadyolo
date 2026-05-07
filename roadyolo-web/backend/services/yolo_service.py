import os
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import base64
from datetime import datetime
import asyncio
import time

os.environ["YOLO_OFFLINE"] = "1"

_model = None
MODEL_PATH = None

CLASS_NAMES = [
    "Transverse Patch",
    "Longitudinal Patch",
    "Transverse Crack",
    "Longitudinal Crack",
    "Manhole Cover",
    "Pothole",
    "Alligator Crack",
]

CLASS_COLORS = {
    "Transverse Patch": (255, 165, 0),
    "Longitudinal Patch": (255, 140, 0),
    "Transverse Crack": (220, 20, 60),
    "Longitudinal Crack": (178, 34, 34),
    "Manhole Cover": (70, 130, 180),
    "Pothole": (148, 0, 211),
    "Alligator Crack": (0, 128, 128),
}

CLASS_SEVERITY = {
    "Transverse Patch": "low",
    "Longitudinal Patch": "low",
    "Transverse Crack": "medium",
    "Longitudinal Crack": "medium",
    "Manhole Cover": "low",
    "Pothole": "critical",
    "Alligator Crack": "high",
}

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def get_model():
    global _model, MODEL_PATH
    if _model is None:
        from ultralytics import YOLO
        from config import get_settings
        settings = get_settings()
        model_path = settings.MODEL_PATH
        if not Path(model_path).exists():
            for candidate in [
                "best.pt",
                "../runs/detect/roadyolo/weights/best.pt",
                "../../runs/detect/roadyolo/weights/best.pt",
                "../../../runs/detect/roadyolo/weights/best.pt",
            ]:
                if Path(candidate).exists():
                    model_path = candidate
                    break
        _model = YOLO(model_path)
        MODEL_PATH = model_path
    return _model


def detect_image(image: np.ndarray, conf: float = 0.25) -> Tuple[np.ndarray, List[Dict]]:
    model = get_model()
    results = model(image, conf=conf, verbose=False)[0]

    detections = []
    annotated = image.copy()

    for box in results.boxes:
        cls_id = int(box.cls[0])
        conf_val = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        class_name = CLASS_NAMES[cls_id] if cls_id < len(CLASS_NAMES) else f"class_{cls_id}"
        color = CLASS_COLORS.get(class_name, (0, 255, 0))

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        label = f"{class_name} {conf_val:.2f}"
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(annotated, (x1, y1 - label_size[1] - 8), (x1 + label_size[0] + 4, y1), color, -1)
        cv2.putText(annotated, label, (x1 + 2, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        detections.append({
            "class_name": class_name,
            "confidence": round(conf_val, 4),
            "bbox": [x1, y1, x2, y2],
            "severity": CLASS_SEVERITY.get(class_name, "medium"),
        })

    return annotated, detections


def image_to_base64(image: np.ndarray) -> str:
    _, buffer = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buffer).decode("utf-8")


async def detect_image_file(file_bytes: bytes, filename: str, conf: float = 0.25) -> Dict:
    loop = asyncio.get_event_loop()

    def _process():
        t0 = time.time()
        nparr = np.frombuffer(file_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("无法解析图片文件")

        annotated, detections = detect_image(image, conf)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        orig_path = UPLOAD_DIR / f"orig_{timestamp}_{filename}"
        ann_path = UPLOAD_DIR / f"ann_{timestamp}_{filename}"
        cv2.imwrite(str(orig_path), image)
        cv2.imwrite(str(ann_path), annotated)

        annotated_b64 = image_to_base64(annotated)
        inference_ms = round((time.time() - t0) * 1000)
        return {
            "detections": detections,
            "count": len(detections),
            "annotated_image": annotated_b64,
            "orig_url": f"/uploads/{orig_path.name}",
            "ann_url": f"/uploads/{ann_path.name}",
            "inference_ms": inference_ms,
            "summary": _summarize(detections),
        }

    return await loop.run_in_executor(None, _process)


async def detect_frame_bytes(frame_bytes: bytes, conf: float = 0.25) -> Dict:
    loop = asyncio.get_event_loop()

    def _process():
        nparr = np.frombuffer(frame_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            return {"detections": [], "count": 0, "annotated_image": ""}
        annotated, detections = detect_image(image, conf)
        return {
            "detections": detections,
            "count": len(detections),
            "annotated_image": image_to_base64(annotated),
        }

    return await loop.run_in_executor(None, _process)


def _summarize(detections: List[Dict]) -> Dict:
    summary = {}
    for d in detections:
        name = d["class_name"]
        summary[name] = summary.get(name, 0) + 1
    return summary
