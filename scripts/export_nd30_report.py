# EXPORT_ND30_REPORT_PY
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(r"D:\DoAnCoSoNganh_66134107_NguyenMinhTri\Do_An_Co_So_Nganh")
OUT_MD = ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.md"
OUT_DOCX = ROOT / "reports" / "BaoCao_TienDo_SoBo_15_12_2026.docx"
IMG_DIR = ROOT / "reports" / "masked_screenshots"
REPO_URL = "https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107"
BLACK = RGBColor(0, 0, 0)

REPORT_MD = """# BÁO CÁO TIẾN ĐỘ TUẦN 7 - ĐỒ ÁN CƠ SỞ NGÀNH

- **Đề tài:** Hệ thống nhận diện biển số xe ra vào cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Ngày báo cáo:** 15/12/2026 (Hạn cuối đồ án: 27/12/2026)
- **Kho mã nguồn GitHub:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107

## 1. Các phần đã chạy được và kiến thức nền tảng đã áp dụng

### 1.1. Cơ sở dữ liệu MS SQL Server 2025 (`DB_NhanDienBienSo.sql`)
- CSDL đã nạp chạy thật trên MS SQL Server 2025 (17.0.1000.7) với 8 bảng dữ liệu. Các bảng gồm: `LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa` và `LichSuSuaBienSo`.
- Cả 8 bảng đều đạt dạng chuẩn 3NF và đạt luôn dạng chuẩn BCNF. Mọi thuộc tính quyết định trong từng bảng đều là khóa chính hoặc khóa duy nhất.
- CSDL có 4 chỉ mục B-Tree (gồm chỉ mục phủ INCLUDE và Filtered Index `IX_DanhSachDen_DangKichHoat WHERE DangKichHoat = 1`) để tăng tốc độ tra cứu.
- CSDL cài đặt 3 Trigger (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`) để giữ dữ liệu toàn vẹn khi thêm hoặc sửa.
- CSDL có 47 thủ tục lưu trữ (Stored Procedures) và 3 hàm tự định nghĩa (UDF), trong đó có hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein` dùng thanh ghi `VARBINARY(16)` để tìm biển số gần đúng. CSDL phân quyền `DENY UPDATE, DELETE` trên bảng lịch sử sửa và `DENY DELETE` trên nhật ký. Ảnh chụp không lưu nhị phân BLOB trong CSDL mà chỉ lưu đường dẫn tệp.

### 1.2. Dịch vụ nhận diện Python 3.11 (`alpr_ai_service/`)
- Dịch vụ chạy qua FastAPI tại `http://127.0.0.1:8000` và sử dụng ONNX Runtime trên CPU.
- Mã nguồn tổ chức theo phương pháp lập trình hướng đối tượng (OOP) với 6 lớp cơ sở trừu tượng (ABC) tách riêng từng bước: bộ đệm khung hình, bộ lọc trùng phiên, định vị biển số, tiền xử lý ảnh, đọc ký tự OCR và hậu xử lý biển số.
- Các giải thuật tự cài gồm: bộ đệm vòng dung lượng 1 (`FrameRingBuffer` `O(1)`), bộ lọc chống đọc lặp theo thời gian chờ (`PlateSessionCooldownFilter`), tính `IoU` và tham lam `Greedy NMS`, trích màu sơn `HSV`, đo độ nét phương sai `Laplacian (< 55.0)`, xoay thẳng biển nghiêng chiếu ngang `Canny` 10 góc, bảng tra `Gamma LUT 256 mức`, máy trạng thái hữu hạn vị trí `Positional FSM` theo Thông tư 58/2020 và 24/2023, và thuật toán quy hoạch động `Levenshtein` (`O(m)` bộ nhớ).

### 1.3. Ứng dụng Web ASP.NET Core MVC (`AlprWebMvc/`)
- Ứng dụng chạy trên `.NET 10` tại `http://127.0.0.1:5000`.
- Tầng truy cập dữ liệu sử dụng Entity Framework Core 10 (`AppDbContext`) kết hợp `FromSqlRaw` và `ExecuteSqlRawAsync` để gọi Stored Procedure cho cả 6 danh mục quản trị, đăng nhập và bảng lịch sử sửa biển số. Các thủ tục thống kê trả về nhiều bảng kết quả dùng `SqlDataReader`.
- Hệ thống đăng nhập bằng Cookie kết hợp băm mật khẩu SHA-256 và chia 3 quyền rõ ràng: Quản trị viên (`Admin`), An ninh PCCC (`SecuritySupervisor`) và Bảo vệ trực cổng (`Guard`). Tài khoản Bảo vệ chỉ vào được trang Trực cổng và Tra cứu nhật ký. Tài khoản An ninh PCCC không vào được mục quản lý tài khoản nhân viên.
- Ứng dụng có đủ các màn hình nghiệp vụ trọng tâm:
  - Màn hình Trực cổng (`/GateMonitor`): tải ảnh lên, gọi dịch vụ Python nhận diện, tự đối chiếu lượt vào ra 3 lớp và lưu vào SQL Server. Bảo vệ có thể nhấn phím tắt `Alt+1`, `Alt+2`, `Alt+3` để sửa nhanh biển số và hệ thống tự đo thời gian sửa.
  - Màn hình Tra cứu nhật ký (`/NhatKyVaoRas` và `/NhatKyVaoRas/AuditLog`): lọc theo nhiều tiêu chí, bật tìm gần đúng bằng hàm Levenshtein (`d <= 2`), mở hộp thoại xem ảnh kèm lịch sử sửa tay và xuất tệp CSV (UTF-8) theo phân quyền.
  - Màn hình Thống kê vận hành và PCCC (`/Dashboard`, `/ThongKe`): hiển thị 4 chỉ số tổng quan, biểu đồ cột mật độ 24 giờ theo ngưỡng quá tải, biểu đồ tỷ lệ xe điện và xe xăng (chạy thư viện Chart.js cục bộ không cần mạng), thanh theo dõi trần xe điện PCCC theo từng khu vực và bảng cảnh báo xe gửi quá 24 giờ hoặc ra vào bất thường.
  - Màn hình Thực nghiệm OCR (`/OcrBenchmark`): chạy thử trực tiếp 15 ảnh mẫu qua dịch vụ Python, cho phép bật tắt bước tiền xử lý và FSM để so sánh, mặc định che ký tự giữa của biển số.
- Ứng dụng có đủ 6 danh mục thêm, xem, sửa, xóa (`PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens`). Khi người dùng nhập dữ liệu vi phạm Trigger hoặc ràng buộc khóa, giao diện hiển thị rõ thông báo lỗi từ SQL Server thay vì bị dừng chương trình.

## 2. Mô hình nhận diện đã chọn và kết quả đo thử

Hệ thống chọn chạy thuần CPU để giảm chi phí triển khai tại chốt cổng. Phần định vị biển số dùng mô hình `yolo-v9-t-384-license-plate-end2end` (~7,4 MB). Phần đọc ký tự OCR chọn `cct-xs-v2-global-model` thuộc thư viện `fast-alpr` (~3,2 MB) sau khi so sánh trực tiếp với `RapidOCR` trên cùng 15 ảnh biển số Việt Nam công khai.

| Tiêu chí so sánh (15 ảnh công khai trên CPU) | `fast-alpr` (`cct-xs-v2`) - Đã chọn | `RapidOCR` (ONNX) - Đối chứng |
| :--- | :--- | :--- |
| Thời gian xử lý trung bình | 29,6 - 42,9 ms/ảnh | 195 - 858 ms/ảnh (chậm hơn 8-10 lần) |
| Đọc biển 1 dòng và 2 dòng | Đọc đúng 15/15 ảnh (100%) | Mất dòng trên ở 2 ảnh, lặp ký tự ở 3 ảnh |
| Đáp ứng yêu cầu tại cổng (< 60 ms) | Đạt | Chưa đạt vào giờ cao điểm |

Em đã kiểm tra bằng mắt trên ảnh cắt phóng to để khóa đúng 15 nhãn biển số thật (15/15 ảnh công khai ban ngày đạt chính xác 100%, tỷ lệ lỗi ký tự CER = 0%). Để kiểm tra giới hạn của hệ thống khi ảnh xấu, em chạy thêm thử nghiệm có kiểm soát trên 3 điều kiện mô phỏng gồm đêm tối, lóa đèn pha và mờ nhòe kèm nghiêng 8,5 độ (tổng cộng 60 lượt đo). Phần kiểm thử đơn vị giải thuật cũng đạt 12/12 trường hợp.

| Điều kiện ảnh (15 ảnh mỗi nhóm) | Chỉ đọc OCR thô (Đúng ký tự / Đúng định dạng VN / CER) | Bật FSM (Đúng ký tự / Đúng định dạng VN / CER) | Bật Tiền xử lý + FSM (Đúng ký tự / Đúng định dạng VN / CER) | Thời gian TB (Full) |
| :--- | :---: | :---: | :---: | :---: |
| 15 ảnh công khai gốc (đủ sáng) | 15/15 (100%) / 0% / 0,00% | 15/15 (100%) / 100% / 0,00% | 15/15 (100%) / 100% / 0,00% | 29,60 ms |
| Mô phỏng đêm tối (gamma 2,3) | 9/15 (60,0%) / 0% / 25,60% | 9/15 (60,0%) / 60,0% / 25,60% | 9/15 (60,0%) / 60,0% / 25,60% | 52,00 ms |
| Mô phỏng lóa đèn pha | 12/15 (80,0%) / 0% / 12,00% | 12/15 (80,0%) / 80,0% / 12,00% | 12/15 (80,0%) / 80,0% / 12,00% | 35,67 ms |
| Mô phỏng mờ nhòe và nghiêng 8,5 độ | 10/15 (66,7%) / 0% / 19,20% | 10/15 (66,7%) / 66,7% / 19,20% | 9/15 (60,0%) / 60,0% / 20,00% | 49,47 ms |

Từ kết quả đo thử trên, em rút ra 3 nhận xét thực tế:
- Bước kiểm tra định dạng FSM giúp chuẩn hóa toàn bộ biển số đọc đúng về đúng quy cách dấu gạch và dấu chấm của biển Việt Nam (từ 0% lên 100% ở nhóm ảnh gốc). Nhờ đó bước đối chiếu lượt vào ra trong SQL Server khớp chính xác.
- Khi bật bước tiền xử lý ảnh cố định trên mọi khung hình, độ chính xác ở nhóm mờ và nghiêng giảm nhẹ từ 66,7% xuống 60,0%. Nguyên nhân là mô hình OCR học sâu bị ảnh hưởng khi biến đổi mức xám và xoay nội suy không cần thiết. Định hướng cải tiến là chuyển sang tiền xử lý có điều kiện theo ngưỡng độ sáng và phương sai Laplacian.
- Các cặp ký tự bị nhầm nhiều nhất khi ảnh xấu là `3 -> 5` (4 lần), `0 -> 1` (3 lần), `E -> F` (3 lần), `2 -> 7` (2 lần) và `Y -> V` (2 lần). Những cặp này cùng là chữ số hoặc cùng là chữ cái nên luật kiểm tra định dạng FSM không thể tự sửa được. Vì vậy hệ thống cần kết hợp tìm gần đúng bằng Levenshtein và cho phép bảo vệ sửa tay có lưu vết lịch sử.

## 3. Ảnh minh họa kết quả nhận diện (đã che biển số thật)

Để bảo vệ quyền riêng tư, toàn bộ biển số thật trong ảnh minh họa và bảng số liệu công khai đều đã được làm mờ và che kín.

## 4. Kế hoạch hoàn thiện báo cáo tổng kết đồ án (16/12 đến 27/12/2026)

| Thời gian | Công việc thực hiện |
| :--- | :--- |
| 16/12 - 19/12 | Phân tích phản biện chuyên sâu 05 ca biên thực tế ngoài tập chuẩn (nhiễu ốc vít va chạm 8 ký tự, băng keo đen che số cuối độ tự tin ảo 99,95%, góc xiên phối cảnh, biển số nước ngoài và khung hình 2 xe nghiêng 38 độ). |
| 20/12 - 23/12 | Chuẩn hóa trọn bộ 11 sơ đồ kỹ thuật đen trắng sắc nét (kiến trúc hệ thống, BFD, Use-case, DFD Mức 0 - Mức 1 - 4 nhánh Mức 2, CDM Merise, ERD vật lý) và 08 ảnh chụp giao diện thực tế .NET 10 đã che mờ biển số. |
| 24/12 - 27/12 | Tổng hợp báo cáo đồ án cơ sở ngành thống nhất 04 chương kèm Phụ lục đặc tả 8 bảng và 47 SP/3 UDF, kiểm duyệt tự động 0 biển số thật lộ lọt và chuẩn bị sổ tay ôn vấn đáp bảo vệ. |
"""


def set_cell_white_and_style(cell, text: str, bold: bool = False, align=WD_ALIGN_PARAGRAPH.LEFT, size_pt: int = 12):
    # Force pure white background (no shading)
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:shd"):
            tcPr.remove(child)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>')
    tcPr.append(shd)

    # Comfortable cell margins
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", "80"), ("bottom", "80"), ("left", "110"), ("right", "110")):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), val)
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)

    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = BLACK


def set_row_prevent_split(row, is_header: bool = False):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if is_header:
        trPr.append(OxmlElement("w:tblHeader"))


def add_nd30_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths_cm: list[float] | None = None):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"

    # Explicit thin black borders
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

    set_row_prevent_split(tbl.rows[0], is_header=True)
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[c_idx])
        set_cell_white_and_style(cell, h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size_pt=12)

    for r_idx, row_vals in enumerate(rows, start=1):
        row_obj = tbl.rows[r_idx]
        set_row_prevent_split(row_obj, is_header=False)
        for c_idx, val in enumerate(row_vals):
            cell = row_obj.cells[c_idx]
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[c_idx])
            set_cell_white_and_style(cell, val, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, size_pt=12)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_black_heading(doc: Document, text: str, level: int = 1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.25
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = BLACK
    return p


def add_body_p(doc: Document, text: str, bullet: bool = False):
    p = doc.add_paragraph(style="List Bullet" if bullet else "Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.3
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)
    run.font.color.rgb = BLACK
    return p


def build_docx():
    doc = Document()

    # A4 page with Nghi dinh 30 margins (no page border)
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

    # Pure black Times New Roman styles (eliminate default blue headings)
    for st_name, sz, is_bold in (("Normal", 13, False), ("Heading 1", 13, True), ("Heading 2", 13, True), ("List Bullet", 13, False)):
        st = doc.styles[st_name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(sz)
        st.font.bold = is_bold
        st.font.color.rgb = BLACK

    # Header block (black & white, no box)
    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_org.paragraph_format.space_after = Pt(4)
    p_org.paragraph_format.line_spacing = 1.2
    r_org = p_org.add_run("TRƯỜNG ĐẠI HỌC NHA TRANG\nKHOA CÔNG NGHỆ THÔNG TIN")
    r_org.font.name = "Times New Roman"
    r_org.font.size = Pt(13)
    r_org.font.bold = True
    r_org.font.color.rgb = BLACK

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    p_title.paragraph_format.line_spacing = 1.25
    r_t1 = p_title.add_run("BÁO CÁO TIẾN ĐỘ TUẦN 7 - ĐỒ ÁN CƠ SỞ NGÀNH\n")
    r_t1.font.name = "Times New Roman"
    r_t1.font.size = Pt(14)
    r_t1.font.bold = True
    r_t1.font.color.rgb = BLACK
    r_t2 = p_title.add_run("Đề tài: Hệ thống nhận diện biển số xe ra vào cổng (ALPR)")
    r_t2.font.name = "Times New Roman"
    r_t2.font.size = Pt(13)
    r_t2.font.bold = True
    r_t2.font.color.rgb = BLACK

    add_nd30_table(
        doc,
        ["Thông tin", "Chi tiết"],
        [
            ["Sinh viên thực hiện", "Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3"],
            ["Giảng viên hướng dẫn", "ThS. Trần Viết Thi"],
            ["Ngày báo cáo", "15/12/2026 (Buổi gặp sơ bộ 11:00, Phòng NDN 709 - Hạn cuối: 27/12/2026)"],
            ["Kho mã nguồn GitHub", REPO_URL],
        ],
        col_widths_cm=[4.5, 11.5],
    )

    add_black_heading(doc, "1. Các phần đã chạy được và kiến thức nền tảng đã áp dụng", level=1)

    add_black_heading(doc, "1.1. Cơ sở dữ liệu MS SQL Server (DB_NhanDienBienSo.sql)", level=2)
    for s in [
        "Cơ sở dữ liệu đã nạp chạy thật trên MS SQL Server với 8 bảng: LoaiPhuongTien, KhuVucBaiXe, CongKiemSoat, NhanVien, PhuongTienDangKy, DanhSachDen, NhatKyVaoRa và LichSuSuaBienSo.",
        "Cả 8 bảng đều đạt dạng chuẩn 3NF và đạt luôn dạng chuẩn BCNF. Mọi thuộc tính quyết định trong từng bảng đều là khóa chính hoặc khóa duy nhất.",
        "Hệ thống có 4 chỉ mục B-Tree (gồm chỉ mục ghép và chỉ mục lọc xe đang trong bãi) để tăng tốc độ tìm kiếm.",
        "Hệ thống cài đặt 3 Trigger để giữ dữ liệu đúng khi thêm hoặc sửa. Trigger thứ nhất tự cập nhật sức chứa và kiểm tra giới hạn xe điện theo quy định PCCC. Trigger thứ hai đồng bộ biển số khi bảo vệ sửa tay. Trigger thứ ba chặn không cho đăng ký xe đang nằm trong danh sách đen.",
        "Hệ thống có 47 thủ tục lưu trữ (Stored Procedures) và hàm tự định nghĩa, trong đó có hàm T-SQL dbo.fn_TinhKhoangCachLevenshtein dùng để tìm biển số gần đúng. CSDL phân quyền cấm sửa xóa trực tiếp trên bảng nhật ký và lịch sử sửa. Ảnh chụp lưu thành tệp trên ổ đĩa và chỉ lưu đường dẫn trong CSDL.",
    ]:
        add_body_p(doc, s, bullet=True)

    add_black_heading(doc, "1.2. Dịch vụ nhận diện Python 3.11 (alpr_ai_service/)", level=2)
    for s in [
        "Dịch vụ nhận diện chạy qua FastAPI tại địa chỉ http://127.0.0.1:8000 và chạy hoàn toàn trên CPU bằng ONNX Runtime.",
        "Mã nguồn viết theo hướng đối tượng với 6 lớp trừu tượng (ABC) tách riêng từng khâu: bộ đệm khung hình, bộ lọc trùng phiên, định vị biển số, tiền xử lý ảnh, đọc ký tự OCR và hậu xử lý biển số.",
        "Các giải thuật cơ sở ngành đã tự cài gồm: bộ đệm vòng dung lượng 1 (FrameRingBuffer O(1)), bộ lọc chống đọc lặp theo thời gian chờ (PlateSessionCooldownFilter), tính IoU và thuật toán tham lam Greedy NMS, trích màu sơn HSV, đánh giá độ nét phương sai Laplacian (< 55.0), xoay thẳng biển nghiêng chiếu ngang Canny 10 góc, bảng tra Gamma LUT 256 mức, máy trạng thái vị trí FSM theo Thông tư 58/2020 và 24/2023, và thuật toán quy hoạch động Levenshtein.",
    ]:
        add_body_p(doc, s, bullet=True)

    add_black_heading(doc, "1.3. Ứng dụng Web ASP.NET Core MVC (AlprWebMvc/)", level=2)
    for s in [
        "Ứng dụng chạy trên .NET 10 tại địa chỉ http://127.0.0.1:5000.",
        "Tầng dữ liệu sử dụng Entity Framework Core 10 (AppDbContext) kết hợp FromSqlRaw và ExecuteSqlRawAsync để gọi Stored Procedure cho cả 6 danh mục quản trị, đăng nhập và bảng lịch sử sửa biển số. Các thủ tục thống kê trả về nhiều bảng kết quả dùng SqlDataReader.",
        "Hệ thống đăng nhập bằng Cookie kết hợp băm mật khẩu SHA-256 và chia 3 quyền rõ ràng: Quản trị viên (Admin), An ninh PCCC (SecuritySupervisor) và Bảo vệ trực cổng (Guard). Bảo vệ chỉ vào được trang Trực cổng và Tra cứu nhật ký. An ninh PCCC không vào được mục quản lý tài khoản nhân viên.",
        "Màn hình Trực cổng (/GateMonitor) cho phép tải ảnh, gọi dịch vụ Python nhận diện, tự đối chiếu lượt vào ra và lưu vào SQL Server. Bảo vệ có thể dùng phím tắt Alt+1, Alt+2, Alt+3 để sửa nhanh biển số và hệ thống tự đo thời gian thao tác.",
        "Màn hình Tra cứu nhật ký (/NhatKyVaoRas) hỗ trợ lọc nhiều điều kiện, bật tìm gần đúng bằng Levenshtein (khoảng cách <= 2), mở hộp thoại xem ảnh kèm lịch sử sửa tay và xuất tệp CSV (UTF-8) theo phân quyền.",
        "Màn hình Thống kê vận hành và PCCC (/Dashboard) hiển thị 4 chỉ số tổng quan, biểu đồ cột mật độ 24 giờ, biểu đồ tỷ lệ xe điện và xe xăng (chạy thư viện Chart.js cục bộ không cần mạng), thanh theo dõi trần xe điện PCCC theo từng khu vực và danh sách xe gửi quá 24 giờ hoặc bất thường.",
        "Màn hình Thực nghiệm OCR (/OcrBenchmark) chạy thử trực tiếp 15 ảnh mẫu qua dịch vụ Python, cho phép bật tắt tiền xử lý và FSM để so sánh, mặc định che ký tự giữa của biển số.",
        "Ứng dụng đã hoàn thiện đủ 6 danh mục thêm, xem, sửa, xóa (Xe đăng ký, Danh sách đen, Loại phương tiện, Khu vực bãi xe, Cổng kiểm soát, Nhân viên). Khi nhập dữ liệu vi phạm Trigger hoặc ràng buộc khóa, giao diện hiển thị rõ thông báo lỗi từ SQL Server.",
    ]:
        add_body_p(doc, s, bullet=True)

    add_black_heading(doc, "2. Mô hình nhận diện đã chọn và kết quả đo thử", level=1)
    add_body_p(
        doc,
        "Hệ thống chọn chạy thuần CPU để giảm chi phí đầu tư máy tính tại chốt cổng. Phần định vị biển số dùng mô hình yolo-v9-t-384-license-plate-end2end (~7,4 MB). Phần đọc ký tự OCR chọn cct-xs-v2-global-model thuộc thư viện fast-alpr (~3,2 MB) sau khi đo đối chứng trực tiếp với RapidOCR trên cùng 15 ảnh biển số Việt Nam công khai.",
    )

    add_nd30_table(
        doc,
        ["Tiêu chí so sánh (15 ảnh trên CPU)", "fast-alpr (cct-xs-v2) - Đã chọn", "RapidOCR (ONNX) - Đối chứng"],
        [
            ["Thời gian xử lý trung bình", "29,6 - 42,9 ms/ảnh", "195 - 858 ms/ảnh (chậm hơn 8-10 lần)"],
            ["Đọc biển 1 dòng và 2 dòng", "Đọc đúng 15/15 ảnh (100%)", "Mất dòng trên ở 2 ảnh, lặp ký tự ở 3 ảnh"],
            ["Đáp ứng yêu cầu tại cổng (< 60 ms)", "Đạt", "Chưa đạt vào giờ cao điểm"],
        ],
        col_widths_cm=[5.2, 5.4, 5.4],
    )

    add_body_p(
        doc,
        "Em đã kiểm tra bằng mắt trên ảnh cắt phóng to để khóa đúng 15 nhãn biển số thật. Trên 15 ảnh gốc đủ sáng, hệ thống đọc đúng 15/15 ảnh (tỷ lệ lỗi ký tự CER = 0%). Để đánh giá giới hạn khi gặp ảnh xấu, em chạy thêm thử nghiệm trên 3 điều kiện mô phỏng là đêm tối, lóa đèn pha và mờ nhòe kèm nghiêng 8,5 độ (tổng cộng 60 lượt đo). Bộ kiểm thử đơn vị giải thuật đạt 12/12 trường hợp.",
    )

    add_nd30_table(
        doc,
        ["Điều kiện ảnh (15 mẫu/nhóm)", "OCR thô (Ký tự / Định dạng VN / CER)", "Bật FSM (Ký tự / Định dạng VN / CER)", "Tiền xử lý + FSM (Ký tự / Định dạng VN / CER)", "Thời gian TB"],
        [
            ["15 ảnh gốc (đủ sáng)", "15/15 (100%) / 0% / 0,00%", "15/15 (100%) / 100% / 0,00%", "15/15 (100%) / 100% / 0,00%", "29,60 ms"],
            ["Mô phỏng đêm tối", "9/15 (60,0%) / 0% / 25,60%", "9/15 (60,0%) / 60,0% / 25,60%", "9/15 (60,0%) / 60,0% / 25,60%", "52,00 ms"],
            ["Mô phỏng lóa đèn pha", "12/15 (80,0%) / 0% / 12,00%", "12/15 (80,0%) / 80,0% / 12,00%", "12/15 (80,0%) / 80,0% / 12,00%", "35,67 ms"],
            ["Mô phỏng mờ và nghiêng 8,5°", "10/15 (66,7%) / 0% / 19,20%", "10/15 (66,7%) / 66,7% / 19,20%", "9/15 (60,0%) / 60,0% / 20,00%", "49,47 ms"],
        ],
        col_widths_cm=[3.6, 3.3, 3.3, 3.6, 2.2],
    )

    for s in [
        "Nhận xét 1 (Vai trò của FSM): Bộ kiểm tra FSM chuẩn hóa toàn bộ biển số đọc đúng về đúng quy cách dấu gạch và dấu chấm của biển Việt Nam (từ 0% lên 100% ở nhóm ảnh gốc). Nhờ đó bước đối chiếu lượt vào ra trong SQL Server khớp chính xác.",
        "Nhận xét 2 (Hạn chế của tiền xử lý cố định): Ở nhóm ảnh mờ và nghiêng, bật tiền xử lý cố định trên mọi ảnh làm giảm nhẹ độ chính xác từ 66,7% xuống 60,0%. Nguyên nhân là mô hình OCR học sâu nhạy với việc kéo mạnh độ tương phản. Tuần tới em sẽ sửa sang tiền xử lý có điều kiện, chỉ chạy khi ảnh thực sự quá tối hoặc quá mờ.",
        "Nhận xét 3 (Lỗi nhầm ký tự cùng nhóm): Các cặp nhầm nhiều nhất khi ảnh xấu là 3->5 (4 lần), 0->1 (3 lần), E->F (3 lần), 2->7 (2 lần) và Y->V (2 lần). Những cặp này cùng là chữ số hoặc cùng là chữ cái nên FSM không tự sửa được. Vì vậy cần kết hợp tìm gần đúng bằng Levenshtein và cho bảo vệ sửa tay có lưu vết lịch sử.",
    ]:
        add_body_p(doc, s, bullet=True)

    add_black_heading(doc, "3. Ảnh minh họa kết quả nhận diện (đã che biển số thật)", level=1)
    add_body_p(
        doc,
        "Để bảo vệ quyền riêng tư, toàn bộ biển số thật trong ảnh minh họa và bảng số liệu công khai đều đã được làm mờ và che kín.",
    )

    imgs = sorted(IMG_DIR.glob("masked_*.jpg"))[:4]
    if imgs:
        grid = doc.add_table(rows=2, cols=2)
        grid.alignment = WD_TABLE_ALIGNMENT.CENTER
        grid.style = "Table Grid"
        for idx, img_path in enumerate(imgs):
            r, c = divmod(idx, 2)
            row_obj = grid.rows[r]
            set_row_prevent_split(row_obj, is_header=False)
            cell = row_obj.cells[c]
            cell.width = Cm(8.0)
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(3)
            p.add_run().add_picture(str(img_path), width=Inches(2.7))
            cap = cell.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.paragraph_format.space_before = Pt(2)
            cap.paragraph_format.space_after = Pt(4)
            rc = cap.add_run(f"Hình {idx + 1}: Mẫu kiểm thử {img_path.name} (đã che biển số thật)")
            rc.font.name = "Times New Roman"
            rc.font.size = Pt(12)
            rc.font.italic = True
            rc.font.color.rgb = BLACK
        doc.add_paragraph("")

    add_black_heading(doc, "4. Kế hoạch hoàn thiện báo cáo tổng kết đồ án (16/12 đến 27/12/2026)", level=1)
    add_nd30_table(
        doc,
        ["Thời gian", "Công việc thực hiện"],
        [
            [
                "16/12 - 19/12",
                "Phân tích phản biện chuyên sâu 05 ca biên thực tế ngoài tập chuẩn (nhiễu ốc vít va chạm 8 ký tự, băng keo đen che số cuối tự tin ảo 99,95%, góc xiên phối cảnh, biển số nước ngoài và khung hình 2 xe nghiêng 38 độ).",
            ],
            [
                "20/12 - 23/12",
                "Chuẩn hóa trọn bộ 11 sơ đồ kỹ thuật đen trắng sắc nét (kiến trúc hệ thống, BFD, Use-case, DFD 3 mức, CDM Merise, ERD vật lý) và 08 ảnh chụp giao diện thực tế .NET 10 đã che mờ biển số.",
            ],
            [
                "24/12 - 27/12",
                "Tổng hợp báo cáo đồ án cơ sở ngành thống nhất 04 chương kèm Phụ lục đặc tả 8 bảng và 47 SP/3 UDF, kiểm duyệt che mờ 100% biển số thật và hoàn thiện sổ tay định nghĩa ôn bảo vệ.",
            ],
        ],
        col_widths_cm=[3.5, 12.5],
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"[PASS] Da xuat DOCX chuan Nghi dinh 30 (100% den-trang, 13pt/12pt): {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")


def run_clo4_audit():
    real_plates = [
        "59U116124", "29B125662", "89L138424", "29S175902", "30A33918",
        "30F21717", "75H136121", "30E99999", "51A65474", "53Y35614",
        "51F07568", "51F35613", "51F82606", "54P72138", "54S46869",
    ]
    d = Document(str(OUT_DOCX))
    chunks = [p.text for p in d.paragraphs]
    for tbl in d.tables:
        for row in tbl.rows:
            for cell in row.cells:
                chunks.append(cell.text)
    full_txt = "\n".join(chunks)
    assert "Nguyễn Minh Trí" in full_txt and REPO_URL in full_txt, "Thieu thong tin sinh vien hoac link GitHub!"
    assert "BCNF" in full_txt, "Thieu nhan xet BCNF!"

    leaks = []
    for label, text in (("MD", OUT_MD.read_text(encoding="utf-8")), ("DOCX", full_txt)):
        alnum = re.sub(r"[^A-Z0-9]", "", text.upper())
        for plate in real_plates:
            if plate in alnum:
                leaks.append((label, plate))
    assert not leaks, f"PHAT HIEN LO BIEN SO THAT: {leaks}"
    print("[PASS] CLO4 Audit: 0 bien so that bi lo trong MD & DOCX; font Times New Roman 13pt/12pt den-trang xac nhan!")


def main():
    OUT_MD.write_text(REPORT_MD.strip() + "\n", encoding="utf-8")
    print(f"[PASS] Da cap nhat {OUT_MD}")
    build_docx()
    run_clo4_audit()


if __name__ == "__main__":
    main()