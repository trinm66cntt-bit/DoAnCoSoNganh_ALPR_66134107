import csv
import os
import sys
from pathlib import Path
import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from alpr_ai_service.app.core.pipeline import AlprGatePipeline
from alpr_ai_service.app.core.postprocessor import VnPlateFsmPostProcessor


def main() -> None:
    sample_dir = PROJECT_ROOT / "datasets" / "sample_vn_plates"
    out_csv = PROJECT_ROOT / "reports" / "benchmark_preliminary.csv"
    out_md = PROJECT_ROOT / "reports" / "benchmark_preliminary.md"
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    pipe = AlprGatePipeline()
    files = sorted(f for f in os.listdir(sample_dir) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    rows = []

    # Warm-up 1 frame to exclude JIT/cache startup from latency measurement
    if files:
        warm_img = cv2.imread(str(sample_dir / files[0]))
        if warm_img is not None:
            pipe.process_image(warm_img, include_images=False)

    for fname in files:
        img = cv2.imread(str(sample_dir / fname))
        if img is None:
            continue
        res = pipe.process_image(img, enable_preprocess=True, enable_fsm=True, include_images=False)
        rows.append(
            {
                "filename": fname,
                "detected": res["detected"],
                "raw_ocr": res["raw_ocr"],
                "after_fsm": res["post_processed_plate"],
                "confidence": res["confidence"],
                "latency_ms": res["latency_ms"],
                "vehicle_type": res["vehicle_type_code"],
                "plate_format": res["plate_format"],
                "condition": res["image_condition"],
                "color": res["dominant_color"],
            }
        )

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    total = len(rows)
    det_ok = sum(1 for r in rows if r["detected"])
    fmt_ok = sum(1 for r in rows if len(VnPlateFsmPostProcessor.strip_plate(r["after_fsm"])) in (7, 8, 9))
    avg_ms = sum(r["latency_ms"] for r in rows) / total if total else 0.0
    avg_conf = sum(r["confidence"] for r in rows) / total if total else 0.0

    md_lines = [
        "# Ket qua Do dac So bo Pipeline ALPR (15 anh bien so VN cong khai)",
        "",
        f"- **Tong so anh kiem thu:** {total}",
        f"- **Ty le dinh vi bien so (YOLO ONNX CPU):** {det_ok}/{total} ({det_ok*100.0/total:.1f}%)",
        f"- **Ty le chuan hoa dung dinh dang bien VN (sau FSM):** {fmt_ok}/{total} ({fmt_ok*100.0/total:.1f}%)",
        f"- **Do tin cay OCR trung binh:** {avg_conf:.2f}%",
        f"- **Do tre xu ly trung binh (CPU ONNX, sau warm-up):** {avg_ms:.1f} ms/anh",
        "",
        "| STT | Tep anh | Dinh vi | OCR goc | Sau FSM VN | Do tin cay (%) | Do tre (ms) | Loai xe |",
        "| :---: | :--- | :---: | :--- | :--- | :---: | :---: | :---: |",
    ]
    for i, r in enumerate(rows, 1):
        # Mask middle digits in public Markdown report to comply with CLO4 privacy
        masked_raw = r["raw_ocr"][:4] + "***" + r["raw_ocr"][-1:] if len(r["raw_ocr"]) >= 6 else r["raw_ocr"]
        masked_fsm = r["after_fsm"][:6] + "***.**" if len(r["after_fsm"]) >= 8 else r["after_fsm"]
        md_lines.append(
            f"| {i} | `{r['filename']}` | {'YES' if r['detected'] else 'NO'} | `{masked_raw}` | `{masked_fsm}` | {r['confidence']:.2f} | {r['latency_ms']} | {r['vehicle_type']} |"
        )

    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"BENCHMARK_DONE: total={total}, detected={det_ok}/{total}, valid_vn={fmt_ok}/{total}, avg_conf={avg_conf:.2f}%, avg_latency={avg_ms:.1f}ms")
    for r in rows:
        print(f"  {r['filename']:18s} | raw={r['raw_ocr']:10s} -> fsm={r['after_fsm']:14s} | {r['confidence']:6.2f}% | {r['latency_ms']:3d}ms | {r['vehicle_type']} | dk={r['condition']}")


if __name__ == "__main__":
    main()