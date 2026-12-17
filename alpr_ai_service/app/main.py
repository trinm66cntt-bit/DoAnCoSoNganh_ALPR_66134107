import json
import os
import tempfile
from pathlib import Path
from typing import List, Optional
import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from alpr_ai_service.app.core.pipeline import AlprGatePipeline
from alpr_ai_service.app.core.postprocessor import VnPlateFsmPostProcessor
from alpr_ai_service.app.schemas import (
    BenchmarkItem,
    BenchmarkResponse,
    HealthResponse,
    RecognizeResponse,
    VideoRecognizeResponse,
)

app = FastAPI(
    title="ALPR Gate AI Service - NTU",
    version="1.0.0",
    description="Python 3.11 ONNX ALPR Service with Vietnamese TT58/TT24 FSM & Levenshtein DP",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5000", "http://localhost:5000", "https://localhost:5001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_pipeline: Optional[AlprGatePipeline] = None


def get_pipeline() -> AlprGatePipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = AlprGatePipeline()
    return _pipeline


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@app.post("/api/v1/recognize", response_model=RecognizeResponse)
async def recognize(
    file: UploadFile = File(...),
    gate_code: str = Form("CONG01"),
    direction: int = Form(1),
    enable_preprocess: bool = Form(True),
    enable_fsm: bool = Form(True),
    active_plates_json: str = Form("[]"),
) -> RecognizeResponse:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty uploaded file")

    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Unsupported or corrupted image")

    try:
        active_plates: List[str] = json.loads(active_plates_json) if active_plates_json else []
        if not isinstance(active_plates, list):
            active_plates = []
    except Exception:
        active_plates = []

    res = get_pipeline().process_image(
        img,
        enable_preprocess=enable_preprocess,
        enable_fsm=enable_fsm,
        active_plates=active_plates,
        include_images=True,
    )
    return RecognizeResponse(**res)


@app.post("/api/v1/recognize-video", response_model=VideoRecognizeResponse)
async def recognize_video(
    file: UploadFile = File(...),
    gate_code: str = Form("CONG01"),
    direction: int = Form(1),
    sample_fps: float = Form(3.0),
    enable_preprocess: bool = Form(True),
    enable_fsm: bool = Form(True),
    active_plates_json: str = Form("[]"),
) -> VideoRecognizeResponse:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty uploaded video file")

    orig_name = (file.filename or "upload.mp4").strip()
    ext = Path(orig_name).suffix.lower()
    allowed_exts = {".mp4", ".avi", ".mov"}
    ctype = (file.content_type or "").lower()
    if ext not in allowed_exts and not ctype.startswith("video/"):
        raise HTTPException(status_code=400, detail="Unsupported video format (expected .mp4, .avi, or .mov)")
    if ext not in allowed_exts:
        ext = ".mp4"

    try:
        active_plates: List[str] = json.loads(active_plates_json) if active_plates_json else []
        if not isinstance(active_plates, list):
            active_plates = []
    except Exception:
        active_plates = []

    tmp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(prefix="alpr_vid_", suffix=ext, delete=False) as tf:
            tf.write(raw_bytes)
            tmp_path = tf.name

        res = get_pipeline().process_video(
            tmp_path,
            sample_fps=sample_fps,
            enable_preprocess=enable_preprocess,
            enable_fsm=enable_fsm,
            active_plates=active_plates,
            include_images=True,
        )
        return VideoRecognizeResponse(**res)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


@app.post("/api/v1/benchmark", response_model=BenchmarkResponse)
def benchmark(enable_preprocess: bool = True, enable_fsm: bool = True) -> BenchmarkResponse:
    project_root = Path(__file__).resolve().parents[2]
    sample_dir = project_root / "datasets" / "sample_vn_plates"
    if not sample_dir.exists():
        raise HTTPException(status_code=404, detail="Sample dataset folder not found")

    files = sorted(
        f for f in os.listdir(sample_dir)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    pipe = get_pipeline()
    items: List[BenchmarkItem] = []
    detected_cnt = 0
    valid_cnt = 0
    latencies: List[int] = []

    for fname in files:
        img = cv2.imread(str(sample_dir / fname))
        if img is None:
            continue
        r = pipe.process_image(img, enable_preprocess=enable_preprocess, enable_fsm=enable_fsm, include_images=False)
        if r["detected"]:
            detected_cnt += 1
        if len(VnPlateFsmPostProcessor.strip_plate(r["post_processed_plate"])) in (7, 8, 9):
            valid_cnt += 1
        latencies.append(r["latency_ms"])
        items.append(
            BenchmarkItem(
                filename=fname,
                detected=r["detected"],
                raw_ocr=r["raw_ocr"],
                post_processed_plate=r["post_processed_plate"],
                confidence=r["confidence"],
                latency_ms=r["latency_ms"],
                image_condition=r["image_condition"],
                vehicle_type_code=r["vehicle_type_code"],
                plate_format=r["plate_format"],
            )
        )

    avg_ms = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    return BenchmarkResponse(
        total=len(items),
        detected_count=detected_cnt,
        valid_vn_format_count=valid_cnt,
        avg_latency_ms=avg_ms,
        items=items,
    )