# Hồ sơ Thiết kế Mô hình Dữ liệu (SAP PowerDesigner 16.7 & SSMS)

Thư mục `designs/` lưu trữ các tệp nguồn mô hình hóa cơ sở dữ liệu quan hệ của hệ thống nhận diện biển số xe ra/vào cổng (`DB_NhanDienBienSo`), đồng bộ trực tiếp với kịch bản gốc `../DB_NhanDienBienSo.sql`.

## Danh mục tệp thiết kế

1. **`ALPR_CDM_Merise.cdm`**: Mô hình dữ liệu quan niệm (Conceptual Data Model) định dạng XML chuẩn của **SAP PowerDesigner 16.7** (`Notation = Merise`). Mô hình gồm 08 thực thể (`LOAI_PHUONG_TIEN`, `KHU_VUC_BAI_XE`, `CONG_KIEM_SOAT`, `NHAN_VIEN`, `PHUONG_TIEN_DANG_KY`, `DANH_SACH_DEN`, `NHAT_KY_VAO_RA`, `LICH_SU_SUA_BIEN_SO`), các định danh chính (Primary Identifiers) và 10 mối kết hợp kèm bản số `(0,n)`, `(1,1)`, `(0,1)`.
2. **`ALPR_Physical_ERD.pdm`**: Lược đồ dữ liệu vật lý (Physical Data Model) định dạng XML chuẩn của **SAP PowerDesigner 16.7** cho hệ quản trị **Microsoft SQL Server**, được dịch ngược trực tiếp từ `DB_NhanDienBienSo.sql` (08 bảng chuẩn 3NF/BCNF, 67 thuộc tính, 10 tham chiếu khóa ngoại `FK_*`, 04 chỉ mục `IX_*`, 03 Trigger `trg_*`).
3. **`ALPR_Schema.dbml`**: Đặc tả lược đồ theo chuẩn DBML (Database Markup Language), hỗ trợ đối chiếu nhanh cấu trúc bảng, kiểu dữ liệu T-SQL và các khóa ngoại trên trình xem trực tuyến `dbdiagram.io` hoặc công cụ VS Code DBML.

## Hướng dẫn mở và kiểm tra mô hình

- **Trên SAP PowerDesigner 16.7**: Mở `PdShell16.exe` -> chọn `File -> Open` -> mở `ALPR_CDM_Merise.cdm` để xem sơ đồ quan niệm Merise hoặc mở `ALPR_Physical_ERD.pdm` để xem lược đồ vật lý PDM và chạy `Tools -> Check Model (F4)`.
- **Trên SQL Server Management Studio (SSMS)**: Sau khi nạp `DB_NhanDienBienSo.sql` vào máy chủ `localhost`, mở nhánh `Databases -> DB_NhanDienBienSo -> Database Diagrams -> New Database Diagram` và chọn đủ 08 bảng của lược đồ `dbo` ở chế độ hiển thị `Column Names and Data Types`.
- **Tái sinh tự động tệp mô hình**: Chạy lệnh `.\.venv\Scripts\python.exe .\scripts\generate_powerdesigner_models.py`.
