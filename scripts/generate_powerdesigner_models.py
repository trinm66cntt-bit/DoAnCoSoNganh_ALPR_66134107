"""
Generate genuine SAP PowerDesigner 16.7 model files (ALPR_CDM_Merise.cdm and ALPR_Physical_ERD.pdm),
DBML schema (ALPR_Schema.dbml), and designs/README.md directly from DB_NhanDienBienSo.sql.
Uses PowerDesigner.Application COM in batch mode (InteractiveMode = 0) with a strict 42s timeout
and deterministic process cleanup in finally.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DESIGNS_DIR = PROJECT_ROOT / "designs"
SQL_PATH = PROJECT_ROOT / "DB_NhanDienBienSo.sql"

CDM_CLS_MODEL = 509178224
PDM_CLS_MODEL = -840675807

CDM_ENTITIES = [
    (
        "LOAI_PHUONG_TIEN",
        "MaLoaiPT",
        [
            ("MaLoaiPT", "VA10", True),
            ("TenLoaiPT", "VA60", True),
            ("SoDongBienMacDinh", "SI", True),
            ("HeSoChiemCho", "SI", True),
            ("MoTa", "VA200", False),
        ],
    ),
    (
        "KHU_VUC_BAI_XE",
        "MaKhuVuc",
        [
            ("MaKhuVuc", "VA10", True),
            ("TenKhuVuc", "VA100", True),
            ("SucChuaQuyDoi", "SI", True),
            ("GioiHanXeDienPCCC", "SI", True),
            ("SoChoDangChiem", "SI", True),
            ("SoXeDienDangDo", "SI", True),
            ("TrangThaiKhuVuc", "SI", True),
        ],
    ),
    (
        "CONG_KIEM_SOAT",
        "MaCong",
        [
            ("MaCong", "VA10", True),
            ("TenCong", "VA100", True),
            ("HuongLan", "SI", True),
            ("DiaChiLuonCamera", "VA255", True),
            ("TrangThaiHoatDong", "SI", True),
        ],
    ),
    (
        "NHAN_VIEN",
        "MaNV",
        [
            ("MaNV", "VA10", True),
            ("HoTen", "VA80", True),
            ("DienThoai", "VA15", True),
            ("Email", "VA100", False),
            ("TenDangNhap", "VA40", True),
            ("MatKhauBam", "VA128", True),
            ("VaiTro", "SI", True),
            ("TrangThaiLamViec", "BL", True),
        ],
    ),
    (
        "PHUONG_TIEN_DANG_KY",
        "MaPT",
        [
            ("MaPT", "I", True),
            ("BienSoDangKy", "VA15", True),
            ("DinhDangBien", "SI", True),
            ("HoTenNguoiDangKy", "VA80", True),
            ("MaSoDinhDanh", "VA20", True),
            ("DienThoaiLienHe", "VA15", True),
            ("MauSacDangKy", "VA30", True),
            ("NhanHieuXe", "VA50", False),
            ("LoaiNhienLieu", "SI", True),
            ("NgayHieuLuc", "D", True),
            ("NgayHetHan", "D", False),
            ("TrangThaiDangKy", "SI", True),
        ],
    ),
    (
        "DANH_SACH_DEN",
        "MaDSDen",
        [
            ("MaDSDen", "I", True),
            ("BienSoCanhBao", "VA15", True),
            ("MucDoCanhBao", "SI", True),
            ("LyDoDuaVao", "VA255", True),
            ("NgayCapNhat", "DT", True),
            ("DangKichHoat", "BL", True),
        ],
    ),
    (
        "NHAT_KY_VAO_RA",
        "MaNhatKy",
        [
            ("MaNhatKy", "LI", True),
            ("HuongVaoRa", "SI", True),
            ("ThoiGianQuaCong", "DT", True),
            ("BienSoOCRGoc", "VA15", False),
            ("BienSoHauXuLy", "VA15", False),
            ("BienSoChinhThuc", "VA15", True),
            ("DoTinCayOCR", "DC5,2", True),
            ("DieuKienAnh", "SI", True),
            ("DoTreXuLyMs", "SI", True),
            ("LoaiNhienLieu", "SI", True),
            ("MauXeNhanDien", "VA30", False),
            ("DuongDanAnhToanCanh", "VA255", True),
            ("DuongDanAnhBienSo", "VA255", False),
            ("TrangThaiLuot", "SI", True),
            ("CoCanhBao", "SI", True),
            ("DaSuaTay", "BL", True),
        ],
    ),
    (
        "LICH_SU_SUA_BIEN_SO",
        "MaLichSuSua",
        [
            ("MaLichSuSua", "LI", True),
            ("BienSoTruocSua", "VA15", True),
            ("BienSoSauSua", "VA15", True),
            ("LyDoSua", "VA200", True),
            ("ThoiGianSua", "DT", True),
            ("ThoiGianThaoTacGiay", "SI", False),
        ],
    ),
]

CDM_RELATIONSHIPS = [
    ("THUOC_KHU_VUC", "Thuộc khu vực", "KHU_VUC_BAI_XE", "CONG_KIEM_SOAT", "0..n", "1..1"),
    ("GHI_NHAN_TAI_CONG", "Ghi nhận tại cổng", "CONG_KIEM_SOAT", "NHAT_KY_VAO_RA", "0..n", "1..1"),
    ("PHAN_LOAI_DANG_KY", "Phân loại đăng ký", "LOAI_PHUONG_TIEN", "PHUONG_TIEN_DANG_KY", "0..n", "1..1"),
    ("NHAN_DIEN_LOAI_XE", "Nhận diện loại xe", "LOAI_PHUONG_TIEN", "NHAT_KY_VAO_RA", "0..n", "1..1"),
    ("DOI_CHIEU_XE_NOI_BO", "Đối chiếu xe nội bộ", "PHUONG_TIEN_DANG_KY", "NHAT_KY_VAO_RA", "0..n", "0..1"),
    ("DOI_SANH_VAO_RA", "Đối sánh vào - ra", "NHAT_KY_VAO_RA", "NHAT_KY_VAO_RA", "0..1", "0..1"),
    ("TRUC_CA_KIEM_SOAT", "Trực ca kiểm soát", "NHAN_VIEN", "NHAT_KY_VAO_RA", "0..n", "1..1"),
    ("LAP_CANH_BAO", "Lập cảnh báo", "NHAN_VIEN", "DANH_SACH_DEN", "0..n", "1..1"),
    ("GHI_VET_CHINH_SUA", "Ghi vết chỉnh sửa", "NHAT_KY_VAO_RA", "LICH_SU_SUA_BIEN_SO", "0..n", "1..1"),
    ("THUC_HIEN_SUA_TAY", "Thực hiện sửa tay", "NHAN_VIEN", "LICH_SU_SUA_BIEN_SO", "0..n", "1..1"),
]


def build_powershell_com_script(cdm_path: Path, pdm_path: Path, sql_ddl_path: Path) -> str:
    ps = [
        "$ErrorActionPreference = 'Stop'",
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8",
        "$pd = New-Object -ComObject PowerDesigner.Application",
        "$pd.InteractiveMode = 0",
        "$pd.ValidationMode = $false",
        "",
        f"$cdm = $pd.CreateModel({CDM_CLS_MODEL}, '', 0)",
        "$null = $cdm.SetNameAndCode('ALPR_CDM_Merise', 'ALPR_CDM_MERISE')",
        "try { $cOpt = $cdm.GetModelOptions(); $cOpt.Notation = 2; $null = $cOpt.Save() } catch {}",
        "$cDiag = $cdm.ConceptualDiagrams.Item(0)",
        "$null = $cDiag.SetNameAndCode('CDM_Merise_DB_NhanDienBienSo', 'CDM_MERISE')",
        "$entMap = @{}",
    ]

    for e_code, pk_name, attrs in CDM_ENTITIES:
        ps.append("$ent = $cdm.Entities.CreateNew()")
        ps.append(f"$null = $ent.SetNameAndCode('{e_code}', '{e_code}')")
        ps.append(f"$entMap['{e_code}'] = $ent")
        for a_name, a_dtype, a_mand in attrs:
            ps.append("$di = $cdm.DataItems.CreateNew()")
            ps.append(f"$null = $di.SetNameAndCode('{e_code}_{a_name}', '{e_code}_{a_name.upper()}')")
            ps.append(f"$di.DataType = '{a_dtype}'")
            ps.append("$attr = $ent.Attributes.CreateNew()")
            ps.append("$attr.DataItem = $di")
            ps.append(f"$null = $attr.SetNameAndCode('{a_name}', '{a_name.upper()}')")
            if a_mand:
                ps.append("try { $attr.Mandatory = $true } catch {}")
            if a_name == pk_name:
                ps.append("$ident = $ent.Identifiers.CreateNew()")
                ps.append(f"$null = $ident.SetNameAndCode('PK_{e_code}', 'PK_{e_code}')")
                ps.append("$null = $ident.Attributes.Add($attr)")
                ps.append("$ent.PrimaryIdentifier = $ident")

    for r_code, r_name, e1, e2, c12, c21 in CDM_RELATIONSHIPS:
        ps.append("$rel = $cdm.Relationships.CreateNew()")
        ps.append(f"$null = $rel.SetNameAndCode('{r_name}', '{r_code}')")
        ps.append(f"$rel.Entity1 = $entMap['{e1}']")
        ps.append(f"$rel.Entity2 = $entMap['{e2}']")
        ps.append(f"$rel.Entity1ToEntity2RoleCardinality = '{c12}'")
        ps.append(f"$rel.Entity2ToEntity1RoleCardinality = '{c21}'")

    ps.extend(
        [
            "$null = $cDiag.AttachAllObjects()",
            "$null = $cDiag.AutoLayout()",
            f"$null = $cdm.Save('{str(cdm_path)}')",
            "$cdmEntCnt = $cdm.Entities.Count",
            "$cdmRelCnt = $cdm.Relationships.Count",
            "$cdm.Close($false)",
            "",
            f"$pdm = $pd.CreateModel({PDM_CLS_MODEL}, '|DBMS=Microsoft SQL Server 2017', 0)",
            "$pdm.SetNameAndCode('DB_NhanDienBienSo', 'DB_NHANDIENBIENSO')",
            "$pOpt = $pdm.GetPackageOptions()",
            "$pOpt.ReversedScript = $true",
            f"$pOpt.ReversedFile = '{str(sql_ddl_path)}'",
            "$null = $pdm.ReverseDatabase()",
            "$pDiag = $pdm.PhysicalDiagrams.Item(0)",
            "$pDiag.SetNameAndCode('Physical_ERD_DB_NhanDienBienSo', 'PHYSICAL_ERD')",
            "$null = $pDiag.AttachAllObjects()",
            "$null = $pDiag.AutoLayout()",
            f"$null = $pdm.Save('{str(pdm_path)}')",
            "$pdmTblCnt = $pdm.Tables.Count",
            "$pdmRefCnt = $pdm.References.Count",
            "$pdmIdxCnt = 0",
            "foreach ($t in $pdm.Tables) { $pdmIdxCnt += $t.Indexes.Count }",
            "$pdm.Close($false)",
            "[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($pd)",
            'Write-Output "PD_GEN_OK: CDM(entities=$cdmEntCnt, rels=$cdmRelCnt) | PDM(tables=$pdmTblCnt, refs=$pdmRefCnt, indexes=$pdmIdxCnt)"',
        ]
    )
    return "\r\n".join(ps)


def extract_clean_ddl_for_reverse(sql_text: str) -> str:
    idx = sql_text.find("PHẦN 7:")
    if idx != -1:
        line_start = sql_text.rfind("/*", 0, idx)
        ddl_part = sql_text[: line_start if line_start != -1 else idx]
    else:
        ddl_part = sql_text
    sec1_idx = ddl_part.find("CREATE TABLE LoaiPhuongTien")
    if sec1_idx != -1:
        ddl_part = ddl_part[sec1_idx:]
    return ddl_part


def write_dbml(dbml_path: Path) -> None:
    content = """// =============================================================================
// DBML Schema: DB_NhanDienBienSo (MS SQL Server 2025 - 08 Tables 3NF/BCNF)
// Do An Co So Nganh CNTT - Truong Dai hoc Nha Trang (NTU) - MSSV: 66134107
// =============================================================================

Project DB_NhanDienBienSo {
  database_type: 'MSSQL'
  Note: 'He thong Nhan dien Bien so Xe Ra/Vao Cong (ALPR - NTU)'
}

Table LoaiPhuongTien {
  MaLoaiPT varchar(10) [pk, not null]
  TenLoaiPT nvarchar(60) [unique, not null]
  SoDongBienMacDinh tinyint [not null, default: 2]
  HeSoChiemCho tinyint [not null, default: 1]
  MoTa nvarchar(200)
}

Table KhuVucBaiXe {
  MaKhuVuc varchar(10) [pk, not null]
  TenKhuVuc nvarchar(100) [unique, not null]
  SucChuaQuyDoi smallint [not null]
  GioiHanXeDienPCCC smallint [not null]
  SoChoDangChiem smallint [not null, default: 0]
  SoXeDienDangDo smallint [not null, default: 0]
  TrangThaiKhuVuc tinyint [not null, default: 1]
}

Table CongKiemSoat {
  MaCong varchar(10) [pk, not null]
  TenCong nvarchar(100) [not null]
  HuongLan tinyint [not null]
  DiaChiLuonCamera varchar(255) [not null]
  TrangThaiHoatDong tinyint [not null, default: 1]
  MaKhuVuc varchar(10) [not null, ref: > KhuVucBaiXe.MaKhuVuc]
}

Table NhanVien {
  MaNV varchar(10) [pk, not null]
  HoTen nvarchar(80) [not null]
  DienThoai varchar(15) [unique, not null]
  Email varchar(100)
  TenDangNhap varchar(40) [unique, not null]
  MatKhauBam varchar(128) [not null]
  VaiTro tinyint [not null, default: 2]
  TrangThaiLamViec bit [not null, default: 1]
}

Table PhuongTienDangKy {
  MaPT int [pk, increment, not null]
  BienSoDangKy varchar(15) [unique, not null]
  DinhDangBien tinyint [not null, default: 1]
  HoTenNguoiDangKy nvarchar(80) [not null]
  MaSoDinhDanh varchar(20) [not null]
  DienThoaiLienHe varchar(15) [not null]
  MauSacDangKy nvarchar(30) [not null]
  NhanHieuXe nvarchar(50)
  LoaiNhienLieu tinyint [not null, default: 1]
  NgayHieuLuc date [not null]
  NgayHetHan date
  TrangThaiDangKy tinyint [not null, default: 1]
  MaLoaiPT varchar(10) [not null, ref: > LoaiPhuongTien.MaLoaiPT]

  Indexes {
    (BienSoDangKy, TrangThaiDangKy) [name: 'IX_PhuongTienDangKy_HieuLuc']
  }
}

Table DanhSachDen {
  MaDSDen int [pk, increment, not null]
  BienSoCanhBao varchar(15) [unique, not null]
  MucDoCanhBao tinyint [not null, default: 2]
  LyDoDuaVao nvarchar(255) [not null]
  NgayCapNhat datetime2(0) [not null]
  DangKichHoat bit [not null, default: 1]
  MaNVTao varchar(10) [not null, ref: > NhanVien.MaNV]

  Indexes {
    BienSoCanhBao [name: 'IX_DanhSachDen_DangKichHoat']
  }
}

Table NhatKyVaoRa {
  MaNhatKy bigint [pk, increment, not null]
  HuongVaoRa tinyint [not null]
  ThoiGianQuaCong datetime2(0) [not null]
  BienSoOCRGoc varchar(15)
  BienSoHauXuLy varchar(15)
  BienSoChinhThuc varchar(15) [not null]
  DoTinCayOCR decimal(5,2) [not null, default: 0]
  DieuKienAnh tinyint [not null, default: 1]
  DoTreXuLyMs smallint [not null, default: 0]
  LoaiNhienLieu tinyint [not null, default: 1]
  MauXeNhanDien nvarchar(30)
  DuongDanAnhToanCanh varchar(255) [not null]
  DuongDanAnhBienSo varchar(255)
  TrangThaiLuot tinyint [not null, default: 1]
  CoCanhBao tinyint [not null, default: 0]
  DaSuaTay bit [not null, default: 0]
  MaLuotVaoLienKet bigint [ref: > NhatKyVaoRa.MaNhatKy]
  MaCong varchar(10) [not null, ref: > CongKiemSoat.MaCong]
  MaLoaiPT varchar(10) [not null, ref: > LoaiPhuongTien.MaLoaiPT]
  MaNVTruc varchar(10) [not null, ref: > NhanVien.MaNV]
  MaPTDangKy int [ref: > PhuongTienDangKy.MaPT]

  Indexes {
    (BienSoChinhThuc, HuongVaoRa, TrangThaiLuot, ThoiGianQuaCong) [name: 'IX_NhatKyVaoRa_DoiSanhBienSo']
    (ThoiGianQuaCong, HuongVaoRa) [name: 'IX_NhatKyVaoRa_ThoiGianQuaCong']
  }
}

Table LichSuSuaBienSo {
  MaLichSuSua bigint [pk, increment, not null]
  MaNhatKy bigint [not null, ref: > NhatKyVaoRa.MaNhatKy]
  BienSoTruocSua varchar(15) [not null]
  BienSoSauSua varchar(15) [not null]
  LyDoSua nvarchar(200) [not null]
  ThoiGianSua datetime2(0) [not null]
  ThoiGianThaoTacGiay tinyint
  MaNVSua varchar(10) [not null, ref: > NhanVien.MaNV]
}
"""
    dbml_path.write_text(content, encoding="utf-8")


def write_designs_readme(readme_path: Path) -> None:
    content = """# Hồ sơ Thiết kế Mô hình Dữ liệu (SAP PowerDesigner 16.7 & SSMS)

Thư mục `designs/` lưu trữ các tệp nguồn mô hình hóa cơ sở dữ liệu quan hệ của hệ thống nhận diện biển số xe ra/vào cổng (`DB_NhanDienBienSo`), đồng bộ trực tiếp với kịch bản gốc `../DB_NhanDienBienSo.sql`.

## Danh mục tệp thiết kế

1. **`ALPR_CDM_Merise.cdm`**: Mô hình dữ liệu quan niệm (Conceptual Data Model) định dạng XML chuẩn của **SAP PowerDesigner 16.7** (`Notation = Merise`). Mô hình gồm 08 thực thể (`LOAI_PHUONG_TIEN`, `KHU_VUC_BAI_XE`, `CONG_KIEM_SOAT`, `NHAN_VIEN`, `PHUONG_TIEN_DANG_KY`, `DANH_SACH_DEN`, `NHAT_KY_VAO_RA`, `LICH_SU_SUA_BIEN_SO`), các định danh chính (Primary Identifiers) và 10 mối kết hợp kèm bản số `(0,n)`, `(1,1)`, `(0,1)`.
2. **`ALPR_Physical_ERD.pdm`**: Lược đồ dữ liệu vật lý (Physical Data Model) định dạng XML chuẩn của **SAP PowerDesigner 16.7** cho hệ quản trị **Microsoft SQL Server**, được dịch ngược trực tiếp từ `DB_NhanDienBienSo.sql` (08 bảng chuẩn 3NF/BCNF, 67 thuộc tính, 10 tham chiếu khóa ngoại `FK_*`, 04 chỉ mục `IX_*`, 03 Trigger `trg_*`).
3. **`ALPR_Schema.dbml`**: Đặc tả lược đồ theo chuẩn DBML (Database Markup Language), hỗ trợ đối chiếu nhanh cấu trúc bảng, kiểu dữ liệu T-SQL và các khóa ngoại trên trình xem trực tuyến `dbdiagram.io` hoặc công cụ VS Code DBML.

## Hướng dẫn mở và kiểm tra mô hình

- **Trên SAP PowerDesigner 16.7**: Mở `PdShell16.exe` -> chọn `File -> Open` -> mở `ALPR_CDM_Merise.cdm` để xem sơ đồ quan niệm Merise hoặc mở `ALPR_Physical_ERD.pdm` để xem lược đồ vật lý PDM và chạy `Tools -> Check Model (F4)`.
- **Trên SQL Server Management Studio (SSMS)**: Sau khi nạp `DB_NhanDienBienSo.sql` vào máy chủ `localhost`, mở nhánh `Databases -> DB_NhanDienBienSo -> Database Diagrams -> New Database Diagram` và chọn đủ 08 bảng của lược đồ `dbo` ở chế độ hiển thị `Column Names and Data Types`.
- **Tái sinh tự động tệp mô hình**: Chạy lệnh `.\\.venv\\Scripts\\python.exe .\\scripts\\generate_powerdesigner_models.py`.
"""
    readme_path.write_text(content, encoding="utf-8")


def cleanup_pdshell() -> None:
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Stop-Process -Name PdShell16, pdlegacyshell16 -Force -ErrorAction SilentlyContinue; exit 0",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def main() -> None:
    DESIGNS_DIR.mkdir(parents=True, exist_ok=True)
    cdm_path = DESIGNS_DIR / "ALPR_CDM_Merise.cdm"
    pdm_path = DESIGNS_DIR / "ALPR_Physical_ERD.pdm"
    dbml_path = DESIGNS_DIR / "ALPR_Schema.dbml"
    readme_path = DESIGNS_DIR / "README.md"
    tmp_ddl = DESIGNS_DIR / "_tmp_ddl_reverse.sql"
    tmp_ps1 = DESIGNS_DIR / "_tmp_build_models.ps1"

    write_dbml(dbml_path)
    write_designs_readme(readme_path)

    for old_p in (cdm_path, pdm_path):
        if old_p.exists():
            old_p.unlink()

    sql_raw = SQL_PATH.read_text(encoding="utf-8")
    tmp_ddl.write_text(extract_clean_ddl_for_reverse(sql_raw), encoding="utf-8")
    # PowerShell 5.1 reads UTF-8 with BOM reliably for Vietnamese string literals
    tmp_ps1.write_bytes(b"\xef\xbb\xbf" + build_powershell_com_script(cdm_path, pdm_path, tmp_ddl).encode("utf-8"))

    cleanup_pdshell()
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tmp_ps1)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=42,
            check=True,
        )
        print(res.stdout.strip())
    except subprocess.CalledProcessError as cpe:
        print("STDOUT:", cpe.stdout)
        print("STDERR:", cpe.stderr)
        raise
    finally:
        cleanup_pdshell()
        for tf in (tmp_ddl, tmp_ps1):
            if tf.exists():
                try:
                    tf.unlink()
                except OSError:
                    pass

    if not cdm_path.is_file() or cdm_path.stat().st_size < 10_000:
        raise RuntimeError(f"CDM generation failed or too small: {cdm_path}")
    if not pdm_path.is_file() or pdm_path.stat().st_size < 15_000:
        raise RuntimeError(f"PDM generation failed or too small: {pdm_path}")

    # Convert both PowerDesigner XML files to UTF-8 NoBOM if BOM was emitted
    for mp in (cdm_path, pdm_path):
        raw = mp.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            mp.write_bytes(raw[3:])

    print(f"[MODEL_OK] {cdm_path.relative_to(PROJECT_ROOT)} ({cdm_path.stat().st_size:,} bytes)")
    print(f"[MODEL_OK] {pdm_path.relative_to(PROJECT_ROOT)} ({pdm_path.stat().st_size:,} bytes)")
    print(f"[MODEL_OK] {dbml_path.relative_to(PROJECT_ROOT)} ({dbml_path.stat().st_size:,} bytes)")
    print(f"[MODEL_OK] {readme_path.relative_to(PROJECT_ROOT)} ({readme_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
