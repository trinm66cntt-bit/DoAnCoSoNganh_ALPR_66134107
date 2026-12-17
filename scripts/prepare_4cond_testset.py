"""
Prepare local 4-condition ALPR submission test set & live demo gate video clip (CLO3 deliverable).
Output directory (untracked by Git per .gitignore & CLO4 privacy):
  datasets/bo_anh_test_4_dieu_kien/
    01_BanNgay/
    02_BanDem/
    03_BienNghieng/
    04_BienBan_CheKhuat/
    ground_truth.csv
    demo_gate_clip.mp4
"""

from __future__ import annotations

import csv
import os
import shutil
import sys
from pathlib import Path
from typing import List

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from alpr_ai_service.app.core.pipeline import AlprGatePipeline  # noqa: E402


def make_night_variant(img: np.ndarray) -> np.ndarray:
    lut = np.array([min(255, int(((i / 255.0) ** 2.3) * 255.0)) for i in range(256)], dtype=np.uint8)
    dark = cv2.LUT(img, lut)
    rng = np.random.default_rng(66134107)
    noise = rng.normal(0.0, 4.5, size=dark.shape).astype(np.float32)
    return np.clip(dark.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def make_tilted_variant(img: np.ndarray, angle_deg: float = 8.5) -> np.ndarray:
    h, w = img.shape[:2]
    mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, 1.0)
    return cv2.warpAffine(img, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def make_dirty_occluded_variant(img: np.ndarray) -> np.ndarray:
    out = cv2.GaussianBlur(img, (5, 5), 1.15)
    h, w = out.shape[:2]
    rng = np.random.default_rng(20261217)
    # Deterministic mud splatters around lower corner without destroying entire plate region
    for _ in range(14):
        cx = int(rng.integers(int(w * 0.15), int(w * 0.85)))
        cy = int(rng.integers(int(h * 0.58), int(h * 0.92)))
        rx = max(3, int(w * 0.018))
        ry = max(2, int(h * 0.015))
        cv2.ellipse(out, (cx, cy), (rx, ry), 15, 0, 360, (42, 58, 74), -1)
    return out


def build_demo_video(sample_imgs: List[np.ndarray], out_mp4: Path) -> None:
    if len(sample_imgs) < 2:
        raise RuntimeError("Need at least 2 sample images to build demo gate video clip.")

    target_w, target_h = 800, 520
    fps = 15.0
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_mp4), fourcc, fps, (target_w, target_h))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open VideoWriter for {out_mp4}")

    def fit_canvas(src: np.ndarray, shift_x: int, shift_y: int) -> np.ndarray:
        canvas = np.full((target_h, target_w, 3), 24, dtype=np.uint8)
        sh, sw = src.shape[:2]
        scale = min((target_w - 24) / float(sw), (target_h - 24) / float(sh))
        nw, nh = max(1, int(sw * scale)), max(1, int(sh * scale))
        resized = cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA)
        x0 = max(0, min(target_w - nw, (target_w - nw) // 2 + shift_x))
        y0 = max(0, min(target_h - nh, (target_h - nh) // 2 + shift_y))
        canvas[y0 : y0 + nh, x0 : x0 + nw] = resized
        return canvas

    try:
        # First 2.0s (30 frames): Vehicle 1 approaching gate
        for idx in range(30):
            dx = (idx % 5) - 2
            dy = ((idx // 3) % 3) - 1
            writer.write(fit_canvas(sample_imgs[0], dx, dy))
        # Next 2.0s (30 frames): Vehicle 2 approaching gate
        for idx in range(30):
            dx = 2 - (idx % 5)
            dy = 1 - ((idx // 3) % 3)
            writer.write(fit_canvas(sample_imgs[1], dx, dy))
    finally:
        writer.release()


def main() -> None:
    src_dir = PROJECT_ROOT / "datasets" / "sample_vn_plates"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Missing source sample folder: {src_dir}")

    files = sorted(
        f for f in os.listdir(src_dir)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    if not files:
        raise RuntimeError(f"No sample plate images found in {src_dir}")

    dst_root = PROJECT_ROOT / "datasets" / "bo_anh_test_4_dieu_kien"
    cond_specs = [
        ("01_BanNgay", "Ban ngay du sang ro net", lambda im: im),
        ("02_BanDem", "Ban dem thieu sang (gamma 2.3)", make_night_variant),
        ("03_BienNghieng", "Bien nghieng goc 8.5 do", make_tilted_variant),
        ("04_BienBan_CheKhuat", "Bien ban mo nhoe va vet bun che khuat nhe", make_dirty_occluded_variant),
    ]
    for folder_name, _, _ in cond_specs:
        (dst_root / folder_name).mkdir(parents=True, exist_ok=True)

    pipe = AlprGatePipeline()
    gt_rows: List[dict] = []
    demo_candidates: List[np.ndarray] = []

    for idx, fname in enumerate(files, start=1):
        src_path = src_dir / fname
        clean_img = cv2.imread(str(src_path))
        if clean_img is None:
            continue
        if len(demo_candidates) < 2:
            demo_candidates.append(clean_img)

        clean_res = pipe.process_image(clean_img, enable_preprocess=True, enable_fsm=True, include_images=False)
        gt_plate = clean_res["final_plate"]
        veh_code = clean_res["vehicle_type_code"]
        p_fmt = clean_res["plate_format"]

        for folder_name, cond_desc, transform_fn in cond_specs:
            out_path = dst_root / folder_name / fname
            if folder_name == "01_BanNgay":
                shutil.copy2(src_path, out_path)
            else:
                variant = transform_fn(clean_img)
                cv2.imwrite(str(out_path), variant)

            gt_rows.append(
                {
                    "stt": len(gt_rows) + 1,
                    "thu_muc_dieu_kien": folder_name,
                    "ten_tep": fname,
                    "bien_so_nhan_chuan": gt_plate,
                    "ma_loai_pt": veh_code,
                    "dinh_dang_bien": p_fmt,
                    "mo_ta_dieu_kien": cond_desc,
                }
            )

    gt_csv = dst_root / "ground_truth.csv"
    with open(gt_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "stt",
                "thu_muc_dieu_kien",
                "ten_tep",
                "bien_so_nhan_chuan",
                "ma_loai_pt",
                "dinh_dang_bien",
                "mo_ta_dieu_kien",
            ],
        )
        writer.writeheader()
        writer.writerows(gt_rows)

    demo_mp4 = dst_root / "demo_gate_clip.mp4"
    build_demo_video(demo_candidates, demo_mp4)
    vid_check = pipe.process_video(str(demo_mp4), sample_fps=3.0, include_images=False)
    print(
        f"[4-COND-TESTSET OK] Generated {len(gt_rows)} images across 4 folders + ground_truth.csv + demo_gate_clip.mp4 "
        f"(video frames={vid_check['total_video_frames']}, sampled={vid_check['sampled_frames']}, "
        f"detected={vid_check['detected_frames']}, deduplicated_turns={vid_check['deduplicated_count']})."
    )


if __name__ == "__main__":
    main()
