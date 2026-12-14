# He thong Nhan dien Bien so xe Ra/Vao Cong (ALPR)

- **Hoc phan:** Do an Co so nganh Cong nghe Thong tin — Truong Dai hoc Nha Trang (NTU)
- **Sinh vien:** Nguyen Minh Tri (MSSV: 66134107 — Lop: 66.CNTT-3)
- **Kien truc:** ASP.NET Core MVC (`AlprWebMvc/`, .NET 10) + MS SQL Server (`DB_NhanDienBienSo.sql`, 8 bang 3NF, 47 SP/UDF, 3 Triggers) + Python 3.11 AI Service (`alpr_ai_service/`, OOP + ONNX Runtime CPU + FSM TT58/TT24 + Levenshtein DP).

## Cau truc thu muc
- `DB_NhanDienBienSo.sql` & `01..03_*.docx`: Dac ta thiet ke CSDL, Backend OOP va Giao dien Web.
- `alpr_ai_service/`: Dich vu nhan dien bien so FastAPI + ONNX CPU + hau xu ly quy tac bien so Viet Nam.
- `AlprWebMvc/`: Ung dung Web quan tri & giam sat truc cong ASP.NET Core MVC.
- `scripts/`: Kich ban chay benchmark thuc nghiem va lam mo bien so bao ve quyen rieng tu.
- `reports/`: Ket qua do dac so bo va anh minh hoa da lam mo bien so.
- `PROGRESS_CLO.md`: Theo doi tien do bam sat chuan dau ra CLO1-CLO4.

## Luu y quyen rieng tu (CLO4)
Moi hinh anh minh hoa trong bao cao va kho ma nguon cong khai deu duoc che/lam mo bien so xe that. Cac tep trong so mo hinh (`.onnx`, `.pt`) va tap du lieu anh tho duoc loai tru qua `.gitignore`.