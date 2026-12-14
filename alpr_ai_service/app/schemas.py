from typing import List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "alpr-ai-service"
    detector: str = "yolo-v9-t-384-license-plate-end2end"
    ocr: str = "cct-xs-v2-global-model"


class CandidatePlate(BaseModel):
    plate: str
    distance: int


class RecognizeResponse(BaseModel):
    detected: bool
    raw_ocr: str = ""
    post_processed_plate: str = ""
    final_plate: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=100.0)
    latency_ms: int = Field(default=0, ge=0)
    image_condition: int = Field(default=1, ge=1, le=5)
    plate_format: int = Field(default=1, ge=1, le=3)
    vehicle_type_code: str = "LP01"
    fuel_type: int = Field(default=1, ge=0, le=3)
    dominant_color: str = "Kh\u00e1c"
    bbox: List[int] = Field(default_factory=list)
    dual_candidates: List[str] = Field(default_factory=list)
    top_candidates: List[CandidatePlate] = Field(default_factory=list)
    crop_image_base64: Optional[str] = None
    annotated_image_base64: Optional[str] = None


class BenchmarkItem(BaseModel):
    filename: str
    detected: bool
    raw_ocr: str
    post_processed_plate: str
    confidence: float
    latency_ms: int
    image_condition: int
    vehicle_type_code: str
    plate_format: int


class BenchmarkResponse(BaseModel):
    total: int
    detected_count: int
    valid_vn_format_count: int
    avg_latency_ms: float
    items: List[BenchmarkItem]