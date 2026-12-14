# SYNC_FINAL_REPORT_PY
import re
import subprocess
import sys
from pathlib import Path
from docx import Document

ROOT = Path(r"D:\DoAnCoSoNganh_66134107_NguyenMinhTri\Do_An_Co_So_Nganh")

README_MD = """# Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)

- **Học phần:** Đồ án Cơ sở ngành Công nghệ Thông tin — Trường Đại học Nha Trang (NTU)
- **Sinh viên thực hiện:** Nguyễn Minh Trí (MSSV: 66134107 — Lớp: 66.CNTT-3)
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- **Kiến trúc:** ASP.NET Core MVC (`AlprWebMvc/`, .NET 10 + EF Core 10 `AppDbContext`) + MS SQL Server (`DB_NhanDienBienSo.sql`, 8 bảng 3NF, 4 chỉ mục B-Tree, 3 Triggers, 47 SP/UDF) + Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện ABC + ONNX Runtime CPU + FSM TT58/TT24 + Levenshtein DP).

## Các phân hệ đã hoàn thiện & kiểm thử E2E
- **Cơ sở dữ liệu (`DB_NhanDienBienSo.sql`):** 8 bảng đạt chuẩn 3NF, 4 Composite/Filtered B-Tree Index (`O(log D)`), 3 Triggers liên bảng, phân quyền vai trò và 47 Stored Procedures / UDF (gồm hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein`).
- **Dịch vụ nhận diện (`alpr_ai_service/`):** FastAPI + ONNX CPU (`yolo-v9-t-384` + `fast-alpr` `cct-xs-v2`, ~29.6–42.9 ms/ảnh), kiến trúc OOP 6 giao diện ABC, tiền xử lý ảnh, FSM luật biển VN (TT58/2020 & TT24/2023) và Levenshtein DP; PASS 9/9 unit tests; đạt **15/15 (100%, CER 0.00%)** trên 15 ảnh công khai gốc và đã chạy thực nghiệm đối chứng **60 lượt Ablation (4 điều kiện × 4 cấu hình)**.
- **Ứng dụng Web (`AlprWebMvc/`):**
  - Tầng dữ liệu chuẩn hóa **EF Core 10 (`AppDbContext` + `FromSqlRaw` / `ExecuteSqlRawAsync`)** cho toàn bộ 6 danh mục CRUD, đăng nhập và Audit Log (giữ `SqlDataReader` cho các SP đa tập kết quả và thống kê phức hợp).
  - Xác thực **Cookie + SHA-256** và phân quyền **RBAC** (`Admin`, `Guard`, `SecuritySupervisor`).
  - **4 màn hình trọng tâm:** Trực cổng `/GateMonitor` (phím tắt `Alt+1..3`, đo giây sửa tay thật), Tra cứu `/NhatKyVaoRas` (Modal Chi tiết/Audit Log, Tìm mờ Levenshtein `d <= 2`, Xuất CSV UTF-8 theo quyền), `/Dashboard` (Chart.js 24h quá tải, ngưỡng PCCC xe điện, xe quá hạn/bất thường) và `/OcrBenchmark` (chạy live 15 ảnh mẫu có bật/tắt Tiền xử lý & FSM, mặc định che ký tự theo CLO4).
  - **Đủ 6/6 danh mục CRUD chuẩn SP SOT355:** `PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens`.

## Chạy nhanh trên Windows

    .\\scripts\\start_demo.ps1

Mở trình duyệt tại `http://127.0.0.1:5000` (tài khoản mẫu: `minhtri_admin / 123456`, `baove_ca1 / 12345678`, `an_ninh_pccc / 123456789`).

## Quyền riêng tư (CLO4)
Toàn bộ ảnh minh họa và bảng số liệu công khai trong `reports/` đều đã làm mờ và che biển số xe thật. Tập ảnh gốc (`datasets/`), file nhãn chuẩn và trọng số model nặng (`.onnx`, `.pt`) được loại trừ khỏi Git qua `.gitignore`.
"""

PROGRESS_MD = """# THEO DÕI TIẾN ĐỘ ĐỒ ÁN CƠ SỞ NGÀNH (CLO1 - CLO4)
- Đề tài: Nhận diện biển số xe ra/vào cổng (ALPR)
- Sinh viên: Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
- Giảng viên hướng dẫn: ThS. Trần Viết Thi
- Kho mã nguồn công khai: https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- Mốc trình bày sơ bộ: 11:00 Thứ Ba 15/12/2026 (Phòng NDN 709) — Hạn cuối: 27/12/2026

## Pha 1 - Hoàn thành trước buổi gặp sơ bộ 15/12/2026
- [x] CLO1/CLO2: 3 tài liệu thiết kế chuẩn học phần NTU (CSDL 3NF 8 bảng, Backend OOP/Big-O, UX/UI Razor MVC) và kịch bản `DB_NhanDienBienSo.sql`
- [x] CLO2: Nạp chạy thật `DB_NhanDienBienSo.sql` lên MS SQL Server (8 bảng 3NF, 4 Composite/Filtered B-Tree Index, 3 Triggers, 47 SP/UDF)
- [x] CLO3: Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện ABC + ONNX CPU + Tiền xử lý + FSM TT58/TT24 + Levenshtein DP); PASS 9/9 unit tests; đối chứng với RapidOCR; xác minh nhãn Ground Truth 15 ảnh gốc (**15/15 = 100%, CER 0.00%**) và chạy Ablation Stress Test 60 lượt (4 điều kiện × 4 cấu hình)
- [x] CLO2/CLO3: ASP.NET Core MVC (`AlprWebMvc/`, .NET 10) chuẩn hóa **EF Core 10 `AppDbContext` + `FromSqlRaw` / `ExecuteSqlRawAsync`** cho 6 danh mục CRUD, đăng nhập & Audit Log; PASS E2E 13/13 tuyến GET + 6/6 `*_CT` + vòng ghi/xóa thật + Cookie Auth SHA-256 RBAC + 4 màn hình trọng tâm + Tìm mờ Levenshtein + Xuất CSV UTF-8
- [x] CLO4: Đẩy kho mã nguồn công khai lên GitHub, kiểm duyệt che mờ 100% biển số thật trong `reports/`, xuất Báo cáo tiến độ sơ bộ `.docx` & `.md` kèm phân tích phản biện lỗi cùng miền ký tự và tiền xử lý

## Pha 2 - Hoàn thiện theo góp ý giảng viên (16/12 -> 27/12/2026)
- [ ] CLO3/CLO4 (16/12 - 19/12): Thu thập và gán nhãn Ground Truth thật **50–150 ảnh thực tế** đủ 4 điều kiện (Ban ngày, Đêm thật, Lóa đèn thật, Biển bẩn/nghiêng 2 dòng); nâng cấp tiền xử lý từ cố định sang **tiền xử lý thích ứng theo ngưỡng độ sáng/mờ** (khắc phục điểm suy giảm ở nhóm Mờ+Nghiêng vừa phát hiện)
- [ ] CLO2/CLO3 (20/12 - 23/12): Bổ sung SignalR real-time (`GateMonitorHub`, lưu thư viện JS cục bộ offline) và nút chụp Webcam (`getUserMedia`) trên Màn hình 1 theo Tài liệu 03; tinh chỉnh theo góp ý trực tiếp của giảng viên
- [ ] CLO1-CLO4 (24/12 - 27/12): Hoàn thiện báo cáo khoa học chính thức (bổ sung sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), rà soát che mờ 100% biển số thật và chuẩn bị slide bảo vệ
"""

REPORT_MD = """# BÁO CÁO TIẾN ĐỘ SƠ BỘ ĐỒ ÁN CƠ SỞ NGÀNH (TUẦN 7/8)

- **Đề tài:** Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí — **MSSV:** 66134107 — **Lớp:** 66.CNTT-3
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn GitHub công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- **Buổi trình bày sơ bộ:** 11:00 Thứ Ba, 15/12/2026 (Phòng NDN 709) — **Hạn cuối:** 27/12/2026

---

## 1. Phần đã chạy được và kiến trúc nền tảng đã áp dụng (CLO1, CLO2, CLO3)

1. **Cơ sở dữ liệu MS SQL Server (`DB_NhanDienBienSo.sql`) — Đã nạp chạy thật:**
   - **8 bảng đạt chuẩn 3NF:** `LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa`, `LichSuSuaBienSo`.
   - **Tối ưu & toàn vẹn dữ liệu:** 4 chỉ mục Composite/Filtered B-Tree (`O(log D)`), 3 Triggers liên bảng (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`), phân quyền `Role_QuanTriVien` / `Role_NhanVienTrucCong` (`DENY DELETE/UPDATE` chống sửa/xóa lịch sử & Audit Log) và **47 Stored Procedures / Functions** (gồm hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein`). Không lưu ảnh BLOB trong CSDL.

2. **Dịch vụ nhận diện Python 3.11 (`alpr_ai_service/`, FastAPI + ONNX CPU tại `http://127.0.0.1:8000`):**
   - Kiến trúc hướng đối tượng OOP (SOT331) với **6 lớp trừu tượng ABC** (`IVideoFrameBuffer`, `ISessionFilter`, `IPlateDetector`, `IPlatePreprocessor`, `IPlateOcrEngine`, `IPlatePostProcessor`) và lớp điều phối `AlprGatePipeline`.
   - Giải thuật cơ sở ngành tự cài (SOT320/INS326): `FrameRingBuffer` dung lượng 1 (`O(1)`), `PlateSessionCooldownFilter`, `compute_iou` + Tham lam `greedy_nms`, `Gamma LUT` 256 ô, `CLAHE + Integral Image Adaptive Threshold`, `Deskew` chiếu ngang, máy trạng thái vị trí **FSM luật biển VN (TT58/2020 & TT24/2023)** và **Quy hoạch động Levenshtein** nén bộ nhớ `O(L)`.

3. **Ứng dụng Web ASP.NET Core MVC (`AlprWebMvc/`, .NET 10 + EF Core 10 tại `http://127.0.0.1:5000`) — Đã kiểm thử E2E thông suốt toàn bộ phân hệ:**
   - **Tầng dữ liệu chuẩn SOT355 (`AppDbContext` + `AlprSqlRepository`):** Đã chuẩn hóa sang **EF Core 10 (`FromSqlRaw` / `ExecuteSqlRawAsync`)** cho toàn bộ 6 danh mục CRUD, xác thực nhân viên và bảng Audit Log (đã kiểm chứng thực thi thật đủ 6 `*_DS`, 6 `*_CT` và vòng `Create -> Delete` có tham số `NULL`); giữ `SqlDataReader` cho các SP thống kê đa tập kết quả và luồng trực cổng.
   - **Xác thực Cookie + SHA-256 & Phân quyền RBAC (`AccountController`, `_NavbarRolePartial`):** Phân tách quyền rạch ròi giữa `Admin`, `Guard` (Bảo vệ chỉ truy cập Trực cổng & Tra cứu nhật ký, bị chặn khỏi Dashboard/Quản trị/Audit Log/Xuất CSV) và `SecuritySupervisor` (An ninh & PCCC).
   - **Màn hình 1 (`/GateMonitor`):** Upload ảnh -> gọi Python AI -> lưu đối sánh Vào/Ra 3 lớp qua `sp_GhiNhanVaDoiSanhVaoRa` -> sửa tay siêu tốc bằng phím tắt `Alt+1..3` + `Enter` (đo thời gian thao tác thực bằng `performance.now()`) gọi `sp_SuaBienSoThuCong` ghi vết Audit Log.
   - **Màn hình 2 (`/NhatKyVaoRas` & `/NhatKyVaoRas/AuditLog`):** Tra cứu đa năng (`sp_TraCuuNhatKyDaNang`), bật **Tìm mờ Levenshtein (`d <= 2`)** gọi trực tiếp `dbo.fn_TinhKhoangCachLevenshtein`, mở Modal Chi tiết xem song song ảnh Vào/Ra + vết hậu kiểm (`DetailsJson`) và **Xuất báo cáo CSV UTF-8 BOM** theo phân quyền.
   - **Màn hình 3 (`/Dashboard`):** 4 thẻ KPI, biểu đồ Chart.js mật độ 24 khung giờ so với ngưỡng quá tải, tỷ lệ Xe điện/Xe xăng, thanh tiến trình ngưỡng PCCC khu vực (`sp_ThongKeKhungGioQuaTaiVaPCCC`) và bảng 2 tab Xe quá hạn >24h / Bất thường (`sp_PhatHienXeRaVaoBatThuong`).
   - **Màn hình 4 (`/OcrBenchmark`):** Chạy trực tiếp kiểm thử 15 ảnh mẫu qua Python `/api/v1/benchmark` (có tùy chọn Ablation bật/tắt Tiền xử lý & FSM, mặc định che ký tự giữa theo CLO4), kết hợp bảng sai số SQL (`sp_ThongKeSaiSoOCRTheoDieuKienAnh`) và phân tích cặp ký tự nhầm.
   - **Đủ 6/6 danh mục CRUD chuẩn SP SOT355:** `PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens` (`_DS/_CT/_Them/_Sua/_Xoa`), bắt trực tiếp lỗi Trigger/FK/CHECK từ SQL Server.

---

## 2. Mô hình nhận diện đã chọn, đối chứng & kết quả thực nghiệm Ablation (CLO3, CLO4)

- **Định vị biển số:** `yolo-v9-t-384-license-plate-end2end` (ONNX CPU, ~7.4 MB).
- **Nhận diện ký tự OCR:** Chọn **`cct-xs-v2-global-model`** (`fast-alpr`, ONNX CPU, ~3.2 MB) chạy thuần CPU (không cần GPU rời đắt tiền) sau khi đo đối chứng trực tiếp với **`RapidOCR`** trên cùng 15 ảnh biển số VN công khai:

| Tiêu chí đo trên cùng 15 ảnh VN công khai (CPU Windows) | `fast-alpr` (`cct-xs-v2` ONNX) — **Đã chọn** | `RapidOCR` (ONNX) — Đối chứng |
| :--- | :--- | :--- |
| Độ trễ xử lý (ms/ảnh) | **29.6 – 42.9 ms TB** | **195 – 858 ms/ảnh** (chậm hơn ~8–10 lần) |
| Đọc đủ biển 1 dòng & 2 dòng | Đọc đúng **15/15 (100%)** | Rớt dòng trên ở 2 ảnh (`vn_06`, `vn_15`), lặp ký tự ở 3 ảnh |
| Đáp ứng mục tiêu cổng (`< 60 ms`) | **Đạt** | Không đạt vào giờ cao điểm |

- **Kiểm thử đơn vị giải thuật (`test_fsm_and_algorithms.py`):** PASS **9/9** ca sửa lỗi OCR tổng hợp cùng IoU/NMS, Levenshtein DP, RingBuffer và CooldownFilter.
- **Kết quả đối chiếu Ground Truth (15 ảnh gốc đã kiểm duyệt bằng mắt trên ảnh phóng to) & Stress Test Ablation (60 lượt đo = 4 điều kiện × 4 cấu hình):**

| Điều kiện ảnh kiểm thử (15 mẫu/nhóm) | `Raw OCR` (Alnum / VN Format / CER) | `+FSM Only` (Alnum / VN Format / CER) | `Full Pre+FSM` (Alnum / VN Format / CER) | Độ trễ TB Full (ms) |
| :--- | :---: | :---: | :---: | :---: |
| **15 ảnh công khai gốc (Ban ngày/Đủ sáng)** | 15/15 (100%) / 0% / 0.00% | **15/15 (100%) / 100% / 0.00%** | **15/15 (100%) / 100% / 0.00%** | **29.60 ms** |
| **Mô phỏng Đêm tối / Thiếu sáng (gamma 2.3)** | 9/15 (60.0%) / 0% / 25.60% | 9/15 (60.0%) / 60.0% / 25.60% | 9/15 (60.0%) / 60.0% / 25.60% | 52.00 ms |
| **Mô phỏng Lóa đèn pha / Chói cục bộ** | 12/15 (80.0%) / 0% / 12.00% | 12/15 (80.0%) / 80.0% / 12.00% | 12/15 (80.0%) / 80.0% / 12.00% | 35.67 ms |
| **Mô phỏng Mờ nhòe + Nghiêng góc 8.5°** | 10/15 (66.7%) / 0% / 19.20% | **10/15 (66.7%) / 66.7% / 19.20%** | 9/15 (60.0%) / 60.0% / 20.00% | 49.47 ms |

- **Phản biện kỹ thuật rút ra từ số liệu thật (CLO4):**
  1. **FSM rất hiệu quả về chuẩn hóa khuôn dạng VN:** Nâng tỷ lệ khớp đúng định dạng biển số VN (`XX-Y1 XXX.XX`, `XXA-XXX.XX`, biển 4 số) từ **0% lên 100%** trên nhóm ảnh gốc và bảo toàn định dạng trên toàn bộ mẫu đọc đúng trong 3 nhóm khắc nghiệt.
  2. **Tiền xử lý cứng không nên áp mù lên mọi khung hình:** Trên nhóm Mờ nhòe + Nghiêng 8.5°, bật tiền xử lý cổ điển cố định làm giảm nhẹ độ chính xác từ `66.7%` xuống `60.0%` (CER tăng từ `19.2%` lên `20.0%`) vì mạng OCR học sâu `cct-xs-v2` nhạy với biến dạng tương phản cục bộ. Hướng khắc phục Pha 2 là chuyển sang **tiền xử lý thích ứng có điều kiện** theo ngưỡng độ sáng/độ nét.
  3. **Lỗi cùng miền ký tự chứng minh vai trò của Levenshtein & Sửa tay Audit Log:** Các cặp nhầm phổ biến nhất trong kiểm thử khắc nghiệt là `3->5` (4 lần), `0->1` (3 lần), `E->F` (3 lần), `2->7` (2 lần), `Y->V` (2 lần). Do hai ký tự nhầm nằm cùng miền số hoặc cùng miền chữ nên FSM cú pháp không thể tự sửa — khẳng định sự cần thiết của **Tìm mờ Levenshtein DP (`d <= 2`)** kết hợp **sửa tay nhanh `Alt+1..3`** có lưu vết bất biến trong `LichSuSuaBienSo`.
- **Quyền riêng tư (CLO4):** Toàn bộ 4 ảnh minh họa trong `reports/masked_screenshots/` và tệp số liệu `reports/benchmark_verified_summary.json` đều đã làm mờ & che biển số xe thật (đã chạy kiểm duyệt tự động 0 biển số thật trong `reports/`).

---

## 3. Phần chưa hoàn thành & Kế hoạch dự kiến hoàn thiện (16/12 -> 27/12/2026)

| Giai đoạn | Hạng mục chưa xong & dự kiến hoàn thiện | Chuẩn đầu ra |
| :--- | :--- | :---: |
| **16/12 – 19/12** | Mở rộng và gán nhãn Ground Truth thật cho **50–150 ảnh thực tế** đủ 4 điều kiện (Ban ngày, Đêm thật, Lóa đèn thật, Biển bẩn/nghiêng 2 dòng); nâng cấp tiền xử lý từ cố định sang **tiền xử lý thích ứng theo ngưỡng sáng/mờ** và đo lại Ablation so sánh | CLO3, CLO4 |
| **20/12 – 23/12** | Bổ sung **SignalR real-time (`GateMonitorHub`)** với thư viện JS lưu cục bộ offline và nút chụp **Webcam (`getUserMedia`)** trên Màn hình 1 theo Tài liệu 03; chỉnh sửa theo góp ý thực tế của giảng viên | CLO2, CLO3 |
| **24/12 – 27/12** | Hoàn thiện báo cáo khoa học chính thức (bổ sung ảnh sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), kiểm duyệt che mờ 100% ảnh biển số thật và chuẩn bị slide bảo vệ | CLO1 – CLO4 |
"""

EXPORT_PY = '''from pathlib import Path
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
    r1 = p_top.add_run("TRƯỜNG ĐẠI HỌC NHA TRANG\\nKHOA CÔNG NGHỆ THÔNG TIN\\n")
    r1.bold = True
    r1.font.size = Pt(12)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = p_title.add_run("BÁO CÁO TIẾN ĐỘ SƠ BỘ ĐỒ ÁN CƠ SỞ NGÀNH (TUẦN 7/8)\\n")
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
'''


def main() -> None:
    assert "Hệ thống Nhận diện Biển số xe" in README_MD, "UTF-8 Vietnamese corrupted!"
    assert "Nguyễn Minh Trí" in REPORT_MD, "UTF-8 Vietnamese corrupted!"

    (ROOT / "README.md").write_text(README_MD, encoding="utf-8")
    (ROOT / "PROGRESS_CLO.md").write_text(PROGRESS_MD, encoding="utf-8")
    (ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.md").write_text(REPORT_MD, encoding="utf-8")
    export_script = ROOT / "scripts" / "export_prelim_report_docx.py"
    export_script.write_text(EXPORT_PY, encoding="utf-8")
    print("[PASS] Wrote UTF-8 Vietnamese README.md, PROGRESS_CLO.md, report .md & export script")

    res = subprocess.run([sys.executable, str(export_script)], check=True, capture_output=True, text=True)
    print(res.stdout.strip())

    # CLO4 privacy audit across text files AND exported DOCX
    real_plates = [
        "59U116124", "29B125662", "89L138424", "29S175902", "30A33918",
        "30F21717", "75H136121", "30E99999", "51A65474", "53Y35614",
        "51F07568", "51F35613", "51F82606", "54P72138", "54S46869",
    ]
    scan_files = [ROOT / "README.md", ROOT / "PROGRESS_CLO.md"]
    scan_files.extend(p for p in (ROOT / "reports").rglob("*") if p.is_file() and p.suffix.lower() in (".md", ".json", ".csv", ".txt"))

    leaks = []
    for f in scan_files:
        alnum = re.sub(r"[^A-Z0-9]", "", f.read_text(encoding="utf-8", errors="ignore").upper())
        for plate in real_plates:
            if plate in alnum:
                leaks.append((str(f.relative_to(ROOT)), plate))

    docx_path = ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.docx"
    d = Document(str(docx_path))
    docx_chunks = [p.text for p in d.paragraphs]
    for tbl in d.tables:
        for row in tbl.rows:
            for cell in row.cells:
                docx_chunks.append(cell.text)
    docx_full = "\n".join(docx_chunks)
    assert "Nguyễn Minh Trí" in docx_full and "https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107" in docx_full, "DOCX missing Vietnamese text or GitHub URL!"
    docx_alnum = re.sub(r"[^A-Z0-9]", "", docx_full.upper())
    for plate in real_plates:
        if plate in docx_alnum:
            leaks.append(("reports/BaoCao_TienDo_SoBo_15_12_2026.docx", plate))

    assert not leaks, f"CLO4 LEAK DETECTED: {leaks}"
    print(f"[PASS] CLO4 Privacy Audit: {len(scan_files)} text files + DOCX checked -> 0 real plates leaked, Vietnamese UTF-8 verified!")


if __name__ == "__main__":
    main()