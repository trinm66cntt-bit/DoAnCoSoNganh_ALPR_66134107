from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[1]
OUT_DOCX = ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.docx"
IMG_DIR = ROOT / "reports" / "masked_screenshots"


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            tbl.rows[r_idx].cells[c_idx].text = val
    doc.add_paragraph("")


def main() -> None:
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11.5)

    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p_top.add_run("TRƯỜNG ĐẠI HỌC NHA TRANG\nKHOA CÔNG NGHỆ THÔNG TIN\n")
    r1.bold = True
    r1.font.size = Pt(12)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = p_title.add_run("BÁO CÁO TIẾN ĐỘ SƠ BỘ ĐỒ ÁN CƠ SỞ NGÀNH (TUẦN 7/8)\n")
    rt.bold = True
    rt.font.size = Pt(14)
    rs = p_title.add_run("Đề tài: Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)")
    rs.bold = True
    rs.font.size = Pt(12)

    add_table(
        doc,
        ["Thông tin", "Chi tiết"],
        [
            ["Sinh viên thực hiện", "Nguyễn Minh Trí — MSSV: 66134107 — Lớp: 66.CNTT-3"],
            ["Giảng viên hướng dẫn", "ThS. Trần Viết Thi"],
            ["Mốc trình bày sơ bộ", "11:00 Thứ Ba, 15/12/2026 (Phòng NDN 709) — Hạn cuối: 27/12/2026"],
            ["Kho mã nguồn GitHub", "(Đính kèm link công khai trong email và README.md)"],
        ],
    )

    doc.add_heading("1. Phần đã chạy được và kiến trúc nền tảng đã áp dụng (CLO1, CLO2, CLO3)", level=1)
    bullets_1 = [
        "Cơ sở dữ liệu MS SQL Server (DB_NhanDienBienSo.sql): Đã nạp chạy thật gồm 8 bảng đạt chuẩn 3NF, 4 chỉ mục Composite/Filtered B-Tree tối ưu tra cứu O(log D), 3 Triggers kiểm soát toàn vẹn liên bảng (sức chứa, ngưỡng PCCC xe điện, đồng bộ sửa tay), phân quyền Role_QuanTriVien / Role_NhanVienTrucCong (DENY DELETE/UPDATE trên bảng nhật ký & Audit Log) và 47 Stored Procedures / Functions. Không lưu BLOB ảnh trong CSDL.",
        "Dịch vụ nhận diện Python 3.11 (alpr_ai_service/, FastAPI + ONNX CPU tại http://127.0.0.1:8000): Tổ chức theo chuẩn OOP (SOT331) gồm 6 lớp trừu tượng ABC (IVideoFrameBuffer, ISessionFilter, IPlateDetector, IPlatePreprocessor, IPlateOcrEngine, IPlatePostProcessor) và lớp điều phối AlprGatePipeline. Tự cài các giải thuật cốt lõi: FrameRingBuffer dung lượng 1 O(1), PlateSessionCooldownFilter, IoU + Tham lam Greedy NMS, Gamma LUT 256 ô, CLAHE + Integral Image Adaptive Threshold, Deskew chiếu ngang, FSM luật biển VN (TT58/2020 & TT24/2023) và Quy hoạch động Levenshtein O(L).",
        "Ứng dụng Web ASP.NET Core MVC (AlprWebMvc/, .NET 10 tại http://127.0.0.1:5000): Kết nối trực tiếp SQL Server qua Stored Procedures và gọi HTTP REST sang Python AI. Đã kiểm thử thông suốt 4 tuyến: /GateMonitor (upload ảnh -> nhận diện -> lưu sp_GhiNhanVaDoiSanhVaoRa -> sửa tay sp_SuaBienSoThuCong), /NhatKyVaoRas (sp_TraCuuNhatKyDaNang), /NhatKyVaoRas/AuditLog (LichSuSuaBienSo) và /ThongKe (OCR & PCCC).",
    ]
    for b in bullets_1:
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("2. Mô hình / Thư viện nhận diện đã chọn, lý do chọn & kết quả đo thử sơ bộ", level=1)
    doc.add_paragraph(
        "Để đảm bảo tính khả thi kinh tế tại chốt cổng (chạy thuần CPU trên máy tính/Mini PC phổ thông, không cần đầu tư GPU rời đắt tiền), hệ thống chọn bộ mô hình ONNX CPU gồm yolo-v9-t-384-license-plate-end2end (~7.4 MB) định vị biển số kết hợp cct-xs-v2-global-model (fast-alpr, ~3.2 MB) nhận diện ký tự sau khi đo đối chứng trực tiếp với RapidOCR trên cùng 15 ảnh biển số VN công khai:"
    )

    add_table(
        doc,
        ["Tiêu chí đo trên cùng 15 ảnh VN công khai (CPU)", "fast-alpr (cct-xs-v2 ONNX) — Đã chọn", "RapidOCR (ONNX) — Đối chứng"],
        [
            ["Độ trễ xử lý (ms/ảnh)", "36.3 ms TB (19–50 ms sau warm-up)", "195 – 858 ms/ảnh (chậm hơn ~8–10 lần)"],
            ["Đọc biển 1 dòng & 2 dòng", "Đọc đủ ký tự trên cả 15/15 ảnh", "Rớt dòng trên ở 2 ảnh (vn_06, vn_15), lặp ký tự ở 3 ảnh"],
            ["Đáp ứng mục tiêu cổng (< 60 ms)", "Đạt", "Không đạt vào giờ cao điểm"],
        ],
    )

    bullets_2 = [
        "Kiểm thử đơn vị giải thuật (alpr_ai_service/tests/test_fsm_and_algorithms.py): PASS 9/9 ca sửa lỗi OCR tổng hợp (O/0, B/8, S/5, Z/7, giao thoa TT58/TT24) cùng IoU/NMS, Levenshtein DP, FrameRingBuffer và CooldownFilter.",
        "Kết quả thử nghiệm sơ bộ trên 15 ảnh biển số VN công khai (scripts/run_benchmark.py): Tỷ lệ định vị đạt 15/15 (100%), tỷ lệ chuẩn hóa đúng khuôn dạng biển VN đạt 15/15, độ trễ trung bình 36.3 ms/ảnh trên CPU. Ghi nhận trung thực: đây mới là bước xác minh pipeline chạy ổn định và độ trễ, chưa phải kết quả đo độ chính xác Ground Truth trên tập lớn.",
        "Phản biện lỗi phát hiện sớm (CLO3/CLO4): Trên mẫu vn_10_10.jpg, OCR đọc nhầm 1 ký tự sê-ri (V -> Y, độ tin cậy 96.15%). Vì cả V và Y đều thuộc miền chữ cái hợp lệ nên FSM cú pháp không thể tự sửa — chứng minh vai trò cần thiết của cơ chế gợi ý Levenshtein + bảo vệ sửa tay trong 1–3 giây có lưu vết bất biến vào LichSuSuaBienSo.",
    ]
    for b in bullets_2:
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("3. Minh họa kết quả nhận diện (đã làm mờ & che biển số thật theo CLO4)", level=1)
    doc.add_paragraph(
        "Tuân thủ nguyên tắc bảo vệ quyền riêng tư, toàn bộ biển số xe thật trong ảnh minh họa và bảng số liệu công khai trên GitHub đều đã được làm mờ Gaussian kết hợp thanh che đen:"
    )

    imgs = sorted(IMG_DIR.glob("masked_*.jpg"))[:4]
    if imgs:
        grid = doc.add_table(rows=2, cols=2)
        grid.style = "Table Grid"
        for idx, img_path in enumerate(imgs):
            r, c = divmod(idx, 2)
            cell = grid.rows[r].cells[c]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(img_path), width=Inches(2.85))
            cap = cell.add_paragraph(f"Hình {idx+1}: Mẫu kiểm thử {img_path.name} (đã che biển số thật)")
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.runs[0].font.size = Pt(9.5)
        doc.add_paragraph("")

    doc.add_heading("4. Phần chưa hoàn thành & Kế hoạch dự kiến hoàn thiện (16/12 -> 27/12/2026)", level=1)
    add_table(
        doc,
        ["Giai đoạn", "Hạng mục chưa xong & dự kiến hoàn thiện", "Chuẩn đầu ra"],
        [
            [
                "16/12 – 19/12",
                "Gán nhãn Ground Truth đầy đủ và mở rộng tập kiểm thử 50–150 ảnh đủ 4 điều kiện (Ban ngày, Ban đêm/Lóa đèn, Biển nghiêng 2 dòng, Biển bẩn/mờ); đo định lượng Ablation trước/sau tiền xử lý & FSM và lập ma trận cặp ký tự nhầm lẫn.",
                "CLO3, CLO4",
            ],
            [
                "20/12 – 23/12",
                "Đồng bộ tầng truy cập dữ liệu của AlprWebMvc từ SqlClient MVP sang EF Core AppDbContext + FromSqlRaw chuẩn học phần SOT355; hoàn thiện đăng nhập phân quyền Cookie (Admin/Guard), 6 danh mục CRUD 5 trang, Dashboard Chart.js (24 khung giờ quá tải & PCCC xe điện), trang OcrBenchmark và SignalR thời gian thực.",
                "CLO2, CLO3",
            ],
            [
                "24/12 – 27/12",
                "Hoàn thiện báo cáo khoa học chính thức (bổ sung sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), rà soát che mờ 100% biển số thật và chuẩn bị slide bảo vệ.",
                "CLO1 – CLO4",
            ],
        ],
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"DOCX_EXPORTED_OK: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    main()