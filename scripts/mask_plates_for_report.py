import sys
from pathlib import Path
import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from alpr_ai_service.app.core.pipeline import AlprGatePipeline


def main() -> None:
    sample_dir = PROJECT_ROOT / "datasets" / "sample_vn_plates"
    out_dir = PROJECT_ROOT / "reports" / "masked_screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)

    targets = ["vn_01_1.jpg", "vn_02_101.jpg", "vn_05_3.jpg", "vn_08_bien_so.jpg"]
    pipe = AlprGatePipeline()
    saved = 0

    for idx, fname in enumerate(targets, 1):
        fpath = sample_dir / fname
        if not fpath.exists():
            continue
        img = cv2.imread(str(fpath))
        if img is None:
            continue
        res = pipe.process_image(img, include_images=False)
        vis = img.copy()
        if res["detected"] and len(res["bbox"]) == 4:
            x1, y1, x2, y2 = res["bbox"]
            roi = vis[y1:y2, x1:x2]
            if roi.size > 0:
                blurred = cv2.GaussianBlur(roi, (51, 51), 0)
                vis[y1:y2, x1:x2] = blurred
            # Add privacy bar over lower digits so real plate cannot be reconstructed (CLO4)
            bar_y1 = y1 + int((y2 - y1) * 0.30)
            bar_y2 = y2
            cv2.rectangle(vis, (x1, bar_y1), (x2, bar_y2), (20, 20, 20), -1)
            cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 200, 0), 3)
            tag = f"[MASKED CLO4] {res['vehicle_type_code']} | Conf:{res['confidence']:.1f}% | {res['latency_ms']}ms"
            cv2.putText(vis, tag, (max(8, x1), max(28, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 220, 0), 2, cv2.LINE_AA)

        out_path = out_dir / f"masked_{idx:02d}.jpg"
        cv2.imwrite(str(out_path), vis, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        saved += 1
        print(f"[MASKED_OK] {fname} -> {out_path.name}")

    print(f"MASKING_DONE: {saved} masked screenshots saved to {out_dir}")


if __name__ == "__main__":
    main()