from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = Path(__file__).resolve().parents[1]
OUT_DOCX = ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.docx"
IMG_DIR = ROOT / "reports" / "masked_screenshots"
REPO_URL = "https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107"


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
            ["Kho mã nguồn GitHub", REPO_URL],
        ],
    )

    doc.add_heading("1. Phần đã chạy được và kiến trúc nền tảng đã áp dụng (CLO1, CLO2, CLO3)", level=1)
    bullets_1 = [
        "Cơ sở dữ liệu MS SQL Server (DB_NhanDienBienSo.sql): Đã nạp chạy thật gồm 8 bảng đạt chuẩn 3NF, 4 chỉ mục Composite/Filtered B-Tree tối ưu tra cứu O(log D), 3 Triggers kiểm soát toàn vẹn liên bảng (sức chứa, ngưỡng PCCC xe điện, đồng bộ sửa tay, chặn đăng ký xe danh sách đen), phân quyền Role_QuanTriVien / Role_NhanVienTrucCong (DENY DELETE/UPDATE trên bảng nhật ký & Audit Log) và 47 Stored Procedures / Functions (gồm hàm T-SQL dbo.fn_TinhKhoangCachLevenshtein). Không lưu ảnh BLOB trong CSDL.",
        "Dịch vụ nhận diện Python 3.11 (alpr_ai_service/, FastAPI + ONNX CPU tại http://127.0.0.1:8000): Kiến trúc OOP (SOT331) với 6 lớp trừu tượng ABC (IVideoFrameBuffer, ISessionFilter, IPlateDetector, IPlatePreprocessor, IPlateOcrEngine, IPlatePostProcessor) và AlprGatePipeline. Tự cài các giải thuật cốt lõi: FrameRingBuffer O(1), PlateSessionCooldownFilter, IoU + Greedy NMS, Gamma LUT 256 ô, CLAHE + Integral Image Adaptive Threshold, Deskew chiếu ngang, FSM luật biển VN (TT58/2020 & TT24/2023) và Quy hoạch động Levenshtein O(L).",
        "Ứng dụng Web ASP.NET Core MVC (AlprWebMvc/, .NET 10 + EF Core 10 tại http://127.0.0.1:5000): Đã chuẩn hóa tầng truy cập dữ liệu sang EF Core 10 (AppDbContext + FromSqlRaw / ExecuteSqlRawAsync) cho 6 danh mục CRUD, đăng nhập và Audit Log (giữ SqlDataReader cho các SP thống kê đa tập kết quả). Kiểm thử E2E thông suốt toàn bộ phân hệ gồm: (a) Xác thực Cookie + băm SHA-256 & phân quyền RBAC tách rạch ròi Admin / Bảo vệ trực cổng / An ninh PCCC; (b) Đủ 4 màn hình trọng tâm theo Tài liệu 03 — /GateMonitor (upload ảnh, đối sánh Vào/Ra, phím tắt Alt+1..3 + Enter sửa tay đo giây thật), /NhatKyVaoRas (tra cứu đa năng, Tìm mờ Levenshtein d <= 2 qua T-SQL, Modal Chi tiết ảnh & Audit Log, Xuất CSV UTF-8 theo quyền), /Dashboard (4 KPI, biểu đồ Chart.js 24h quá tải & PCCC xe điện, bảng xe quá hạn/bất thường), /OcrBenchmark (chạy trực tiếp 15 ảnh mẫu qua Python AI có bật/tắt Tiền xử lý & FSM, mặc định che ký tự theo CLO4); (c) Đủ 6/6 danh mục CRUD chuẩn SP SOT355 (PhuongTienDangKys, DanhSachDens, LoaiPhuongTiens, KhuVucBaiXes, CongKiemSoats, NhanViens) bắt trực tiếp thông báo lỗi Trigger/FK/CHECK từ SQL Server.",
    ]
    for b in bullets_1:
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("2. Mô hình nhận diện đã chọn, đối chứng & kết quả thực nghiệm Ablation (CLO3, CLO4)", level=1)
    doc.add_paragraph(
        "Để đảm bảo tính khả thi kinh tế tại chốt cổng (chạy thuần CPU trên máy tính/Mini PC phổ thông, không cần GPU rời), hệ thống chọn bộ mô hình ONNX CPU gồm yolo-v9-t-384-license-plate-end2end (~7.4 MB) định vị biển số kết hợp cct-xs-v2-global-model (fast-alpr, ~3.2 MB) nhận diện ký tự sau khi đo đối chứng trực tiếp với RapidOCR trên cùng 15 ảnh biển số VN công khai:"
    )

    add_table(
        doc,
        ["Tiêu chí đo trên 15 ảnh VN công khai (CPU)", "fast-alpr (cct-xs-v2 ONNX) — Đã chọn", "RapidOCR (ONNX) — Đối chứng"],
        [
            ["Độ trễ xử lý (ms/ảnh)", "29.6 – 42.9 ms TB", "195 – 858 ms/ảnh (chậm hơn ~8–10 lần)"],
            ["Đọc biển 1 dòng & 2 dòng", "Đọc đúng 15/15 (100%)", "Rớt dòng trên ở 2 ảnh (vn_06, vn_15), lặp ký tự ở 3 ảnh"],
            ["Đáp ứng mục tiêu cổng (< 60 ms)", "Đạt", "Không đạt vào giờ cao điểm"],
        ],
    )

    doc.add_paragraph(
        "Sau khi kiểm duyệt bằng mắt trên ảnh cắt phóng to để khóa 15 nhãn Ground Truth chuẩn (đạt 15/15 = 100%, CER = 0.00% trên nhóm ảnh gốc), hệ thống chạy thực nghiệm Ablation có kiểm soát (60 lượt đo = 4 điều kiện ảnh x 4 cấu hình bật/tắt Tiền xử lý & FSM) và PASS 9/9 ca kiểm thử đơn vị (test_fsm_and_algorithms.py):"
    )

    add_table(
        doc,
        ["Điều kiện ảnh (15 mẫu/nhóm)", "Raw OCR (Alnum / VN Format / CER)", "+FSM Only (Alnum / VN Format / CER)", "Full Pre+FSM (Alnum / VN Format / CER)", "Độ trễ TB Full"],
        [
            ["15 ảnh công khai gốc (Ban ngày)", "15/15 (100%) / 0% / 0.00%", "15/15 (100%) / 100% / 0.00%", "15/15 (100%) / 100% / 0.00%", "29.60 ms"],
            ["Mô phỏng Đêm tối (gamma 2.3)", "9/15 (60.0%) / 0% / 25.60%", "9/15 (60.0%) / 60.0% / 25.60%", "9/15 (60.0%) / 60.0% / 25.60%", "52.00 ms"],
            ["Mô phỏng Lóa đèn pha", "12/15 (80.0%) / 0% / 12.00%", "12/15 (80.0%) / 80.0% / 12.00%", "12/15 (80.0%) / 80.0% / 12.00%", "35.67 ms"],
            ["Mô phỏng Mờ nhòe + Nghiêng 8.5°", "10/15 (66.7%) / 0% / 19.20%", "10/15 (66.7%) / 66.7% / 19.20%", "9/15 (60.0%) / 60.0% / 20.00%", "49.47 ms"],
        ],
    )

    bullets_2 = [
        "Phản biện 1 (Vai trò của FSM): Trên 15 ảnh gốc đủ sáng, FSM nâng tỷ lệ khớp đúng định dạng biển VN (XX-Y1 XXX.XX, XXA-XXX.XX, biển 4 số) từ 0% lên 100% và duy trì đúng định dạng trên mọi mẫu đọc đúng ở 3 nhóm điều kiện khắc nghiệt, đảm bảo đối sánh Vào/Ra trong SQL Server không bị sai lệch dấu gạch/chấm.",
        "Phản biện 2 (Hạn chế của tiền xử lý cố định): Ở nhóm Mờ nhòe + Nghiêng 8.5°, bật tiền xử lý cổ điển cứng trên mọi ảnh lại làm giảm nhẹ độ chính xác từ 66.7% xuống 60.0% (CER tăng 19.2% -> 20.0%) do mạng OCR học sâu nhạy với biến dạng tương phản cục bộ. Phát hiện này định hướng Pha 2 nâng cấp sang tiền xử lý thích ứng theo ngưỡng độ sáng/độ nét thay vì áp cứng.",
        "Phản biện 3 (Lỗi cùng miền ký tự chứng minh cần Levenshtein + Audit Log): Các cặp nhầm nhiều nhất khi ảnh xấu là 3->5 (4 lần), 0->1 (3 lần), E->F (3 lần), 2->7 (2 lần), Y->V (2 lần). Do các ký tự nhầm nằm cùng miền số hoặc cùng miền chữ nên FSM cú pháp không thể tự sửa — chứng minh sự cần thiết của cơ chế phòng thủ 3 lớp: FSM -> Tìm mờ Levenshtein DP (d <= 2) -> Bảo vệ sửa tay nhanh Alt+1..3 lưu vết bất biến vào LichSuSuaBienSo.",
    ]
    for b in bullets_2:
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("3. Minh họa kết quả nhận diện (đã làm mờ & che biển số thật theo CLO4)", level=1)
    doc.add_paragraph(
        "Tuân thủ nguyên tắc bảo vệ quyền riêng tư, toàn bộ biển số xe thật trong ảnh minh họa và bảng số liệu công khai trên GitHub đều đã được làm mờ Gaussian kết hợp thanh che đen (đã chạy kiểm duyệt tự động 0 biển số thật trong thư mục reports/):"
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
                "Mở rộng và gán nhãn Ground Truth thật cho 50–150 ảnh thực tế đủ 4 điều kiện (Ban ngày, Đêm thật, Lóa đèn thật, Biển bẩn/nghiêng 2 dòng); nâng cấp tiền xử lý từ cố định sang tiền xử lý thích ứng theo ngưỡng độ sáng/mờ và đo lại Ablation so sánh.",
                "CLO3, CLO4",
            ],
            [
                "20/12 – 23/12",
                "Bổ sung SignalR đẩy sự kiện thời gian thực (GateMonitorHub với thư viện JS lưu cục bộ offline) và chụp Webcam (getUserMedia) trên Màn hình 1 theo Tài liệu 03; tinh chỉnh theo góp ý thực tế của giảng viên.",
                "CLO2, CLO3",
            ],
            [
                "24/12 – 27/12",
                "Hoàn thiện báo cáo khoa học chính thức (bổ sung sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), kiểm duyệt che mờ 100% biển số thật và chuẩn bị slide bảo vệ.",
                "CLO1 – CLO4",
            ],
        ],
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"DOCX_EXPORTED_OK: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
