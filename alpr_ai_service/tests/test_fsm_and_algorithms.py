import sys
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from alpr_ai_service.app.core.detector import YoloOnnxPlateDetector
from alpr_ai_service.app.core.postprocessor import VnPlateFsmPostProcessor
from alpr_ai_service.app.core.ring_buffer import FrameRingBuffer
from alpr_ai_service.app.core.session_filter import PlateSessionCooldownFilter


def run_all_tests() -> None:
    fsm = VnPlateFsmPostProcessor()

    # 1. All synthetic OCR confusion cases from DB_NhanDienBienSo.sql
    cases = [
        ("79AA12B4S", [], 1.4, "79-AA 128.45"),
        ("79A8O5678", ["79-AB 056.78"], 1.4, "79-AB 056.78"),
        ("79Z1O45OO", [], 1.4, "79-Z1 045.00"),
        ("Z9AC2O911", [], 1.4, "79-AC 209.11"),
        ("79N1999B8", [], 1.4, "79-N1 999.88"),
        ("79N1234S6", [], 1.4, "79-N1 234.56"),
        ("54P72138", [], 1.4, "54-P7 2138"),
        ("30A33918", [], 3.5, "30A-339.18"),
        ("79A51239", [], 1.5, "79A-512.39"),
    ]
    for raw, active, aspect, expected in cases:
        res = fsm.normalize_and_repair(raw, active_plates=active, aspect_ratio=aspect)
        got = res["final_plate"]
        assert got == expected, f"FSM FAIL for {raw}: expected={expected}, got={got}"

    # 2. Levenshtein DP tests
    assert fsm.levenshtein_dp("79-N1 999.88", "79-N1 999.88") == 0
    assert fsm.levenshtein_dp("79-N1 999.88", "79-N1 999.89") == 1
    assert fsm.levenshtein_dp("79-Z1 045.00", "79-Z1 045.67") == 2

    # 3. IoU & Greedy NMS tests
    iou = YoloOnnxPlateDetector.compute_iou((0, 0, 100, 100), (50, 0, 150, 100))
    assert abs(iou - (5000.0 / 15000.0)) < 1e-6
    kept = YoloOnnxPlateDetector.greedy_nms(
        [(0, 0, 100, 100), (5, 5, 102, 102), (200, 200, 300, 260)],
        [0.95, 0.80, 0.90],
        iou_threshold=0.45,
    )
    assert kept == [0, 2], f"NMS FAIL: got {kept}"

    # 4. Capacity-1 FrameRingBuffer overwrite test
    buf = FrameRingBuffer()
    buf.push_frame(np.zeros((10, 10, 3), dtype=np.uint8))
    buf.push_frame(np.ones((10, 10, 3), dtype=np.uint8) * 255)
    latest = buf.pop_latest()
    assert latest is not None and int(latest[0, 0, 0]) == 255
    assert buf.pop_latest() is None

    # 5. Cooldown session filter fuzzy dedup test
    filt = PlateSessionCooldownFilter(cooldown_sec=7.0)
    assert filt.update_and_check("79-N2 661.34", 92.0, now_ts=100.0) is True
    assert filt.update_and_check("79-N2 661.39", 97.5, now_ts=102.0) is False  # Levenshtein = 1 inside window
    assert filt.update_and_check("79-N2 661.34", 98.0, now_ts=110.0) is True   # Expired cooldown
    flushed = filt.flush_ready_sessions(now_ts=120.0)
    assert len(flushed) == 1

    print("ALL_UNIT_TESTS_PASSED: FSM(9/9) + Levenshtein + IoU/NMS + RingBuffer + CooldownFilter")


if __name__ == "__main__":
    run_all_tests()