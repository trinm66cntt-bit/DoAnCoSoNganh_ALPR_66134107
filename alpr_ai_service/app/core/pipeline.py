import base64
import time
from typing import List, Optional
import cv2
import numpy as np
from fast_alpr import ALPR

from alpr_ai_service.app.interfaces.alpr_interfaces import (
    IPlateDetector,
    IPlateOcrEngine,
    IPlatePostProcessor,
    IPlatePreprocessor,
)
from alpr_ai_service.app.core.detector import YoloOnnxPlateDetector
from alpr_ai_service.app.core.ocr_engine import OnnxPlateOcr
from alpr_ai_service.app.core.postprocessor import VnPlateFsmPostProcessor
from alpr_ai_service.app.core.preprocessor import PlatePreprocessor
from alpr_ai_service.app.core.ring_buffer import FrameRingBuffer
from alpr_ai_service.app.core.session_filter import PlateSessionCooldownFilter


class AlprGatePipeline:
    """Facade orchestrating all OOP ALPR stages (SOT331 Dependency Injection)."""

    def __init__(
        self,
        detector: Optional[IPlateDetector] = None,
        preprocessor: Optional[IPlatePreprocessor] = None,
        ocr_engine: Optional[IPlateOcrEngine] = None,
        postprocessor: Optional[IPlatePostProcessor] = None,
    ) -> None:
        if detector is None or ocr_engine is None:
            alpr_bundle = ALPR(
                detector_model="yolo-v9-t-384-license-plate-end2end",
                ocr_model="cct-xs-v2-global-model",
                ocr_device="cpu",
            )
            detector = detector or YoloOnnxPlateDetector(alpr_bundle.detector)
            ocr_engine = ocr_engine or OnnxPlateOcr(alpr_bundle.ocr)

        self._buffer = FrameRingBuffer()
        self._session_filter = PlateSessionCooldownFilter(cooldown_sec=7.0)
        self._detector: IPlateDetector = detector
        self._preprocessor: IPlatePreprocessor = preprocessor or PlatePreprocessor()
        self._ocr: IPlateOcrEngine = ocr_engine
        self._postprocessor: IPlatePostProcessor = postprocessor or VnPlateFsmPostProcessor()

    @staticmethod
    def _encode_jpg_b64(img: np.ndarray, max_width: int = 800, quality: int = 82) -> str:
        if img is None or img.size == 0:
            return ""
        h, w = img.shape[:2]
        if w > max_width:
            scale = max_width / float(w)
            img = cv2.resize(img, (max_width, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
        if not ok:
            return ""
        return base64.b64encode(buf.tobytes()).decode("ascii")

    def process_image(
        self,
        image: np.ndarray,
        enable_preprocess: bool = True,
        enable_fsm: bool = True,
        active_plates: Optional[List[str]] = None,
        include_images: bool = True,
    ) -> dict:
        t0 = time.perf_counter()
        self._buffer.push_frame(image)
        frame = self._buffer.pop_latest()
        if frame is None:
            return {"detected": False, "latency_ms": 0}

        detections = self._detector.detect_plates(frame)
        if not detections:
            latency_ms = int(round((time.perf_counter() - t0) * 1000))
            return {
                "detected": False,
                "raw_ocr": "",
                "post_processed_plate": "",
                "final_plate": "",
                "confidence": 0.0,
                "latency_ms": latency_ms,
                "image_condition": 5,
                "plate_format": 3,
                "vehicle_type_code": "LP01",
                "fuel_type": 1,
                "dominant_color": "Kh\u00e1c",
                "bbox": [],
                "dual_candidates": [],
                "top_candidates": [],
                "crop_image_base64": None,
                "annotated_image_base64": self._encode_jpg_b64(frame) if include_images else None,
            }

        best = detections[0]
        x1, y1, x2, y2 = best["bbox"]
        crop = frame[y1:y2, x1:x2]

        prep = self._preprocessor.preprocess_plate(crop, enable_preprocess=enable_preprocess)
        raw_text, raw_conf = self._ocr.recognize_plate(prep["raw_crop"])

        chosen_text, chosen_conf = raw_text, raw_conf
        chosen_crop = prep["raw_crop"]
        if enable_preprocess and prep["image_condition"] in (2, 3, 4):
            enh_text, enh_conf = self._ocr.recognize_plate(prep["enhanced_crop"])
            if enh_text and (enh_conf > raw_conf + 1.5 or len(VnPlateFsmPostProcessor.strip_plate(enh_text)) > len(VnPlateFsmPostProcessor.strip_plate(raw_text))):
                chosen_text, chosen_conf = enh_text, enh_conf
                chosen_crop = prep["enhanced_crop"]

        if enable_fsm:
            fsm_res = self._postprocessor.normalize_and_repair(
                chosen_text,
                active_plates=active_plates,
                aspect_ratio=best["aspect_ratio"],
            )
            post_plate = fsm_res["post_processed_plate"]
            final_plate = fsm_res["final_plate"]
            plate_format = fsm_res["plate_format"]
            dual_cands = fsm_res["dual_candidates"]
            top_cands = fsm_res["top_candidates"]
            fuel_type = 2 if (fsm_res["is_ev_series"] and best["vehicle_type_code"] == "LP01") else 1
        else:
            post_plate = chosen_text
            final_plate = chosen_text
            plate_format = 3
            dual_cands = []
            top_cands = []
            fuel_type = 1

        # Refine vehicle_type_code from plate format (car5/car4 -> LP03 even on 2-line rear car plate)
        vehicle_type_code = best["vehicle_type_code"]
        if len(VnPlateFsmPostProcessor.strip_plate(final_plate)) == 8 and "-" in final_plate and final_plate.index("-") == 3:
            vehicle_type_code = "LP03"
        elif len(VnPlateFsmPostProcessor.strip_plate(final_plate)) == 9:
            vehicle_type_code = "LP01"

        latency_ms = int(round((time.perf_counter() - t0) * 1000))

        crop_b64 = None
        ann_b64 = None
        if include_images:
            annotated = frame.copy()
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 220, 0), 3)
            label = f"{final_plate} ({chosen_conf:.1f}%)"
            cv2.putText(
                annotated,
                label,
                (x1, max(24, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 220, 0),
                2,
                cv2.LINE_AA,
            )
            crop_b64 = self._encode_jpg_b64(chosen_crop, max_width=320, quality=90)
            ann_b64 = self._encode_jpg_b64(annotated, max_width=900, quality=82)

        return {
            "detected": True,
            "raw_ocr": chosen_text,
            "post_processed_plate": post_plate,
            "final_plate": final_plate,
            "confidence": chosen_conf,
            "latency_ms": latency_ms,
            "image_condition": prep["image_condition"],
            "plate_format": plate_format,
            "vehicle_type_code": vehicle_type_code,
            "fuel_type": fuel_type,
            "dominant_color": best["dominant_color"],
            "bbox": [x1, y1, x2, y2],
            "dual_candidates": dual_cands,
            "top_candidates": top_cands,
            "crop_image_base64": crop_b64,
            "annotated_image_base64": ann_b64,
        }