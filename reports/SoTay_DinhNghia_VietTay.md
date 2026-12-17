# SỔ TAY ĐỊNH NGHĨA VIẾT TAY ÔN VẤN ĐÁP ĐỒ ÁN CƠ SỞ NGÀNH
**Đề tài:** Hệ thống Nhận diện biển số xe ra/vào cổng (ALPR), Trường Đại học Nha Trang (NTU)
**Sinh viên thực hiện:** Nguyễn Minh Trí (MSSV: `66134107`, Lớp: `66.CNTT-3`)

> **Hướng dẫn chép tay ôn bảo vệ:** Sổ tay này gồm đúng **33 thuật ngữ** xuất hiện trong báo cáo đồ án cơ sở ngành và khớp trực tiếp với mã nguồn thực tế, kèm mã học phần nền tảng thuộc chương trình đào tạo Công nghệ Thông tin của Trường Đại học Nha Trang. Mỗi mục gồm đúng 2 câu tiếng Việt ngắn gọn, dễ nhớ: câu 1 nêu định nghĩa bản chất kỹ thuật, câu 2 chỉ rõ vị trí áp dụng trong hệ thống kiểm soát cổng ALPR.

---

## Phần 1. Nền tảng Thiết kế & Văn bản Pháp lý (04 mục)

1. **Lập trình hướng đối tượng (OOP, phương pháp lập trình, không phải ngôn ngữ)** *(Học phần: SOT331)*
   OOP là một phương pháp lập trình tổ chức phần mềm xoay quanh các đối tượng đóng gói chung dữ liệu trạng thái và hành vi xử lý dựa trên bốn tính chất trừu tượng hóa, đóng gói, kế thừa và đa hình, không phải tên của một ngôn ngữ lập trình cụ thể như C++, C#, Java hay Python. Trong hệ thống ALPR, tầng Python AI định nghĩa 06 giao diện lớp cơ sở trừu tượng (`ABC`) gồm `IVideoFrameBuffer`, `ISessionFilter`, `IPlateDetector`, `IPlatePreprocessor`, `IPlateOcrEngine` và `IPlatePostProcessor`, được lớp điều phối `AlprGatePipeline` kết nối qua hàm khởi tạo.

2. **Mô hình kiến trúc MVC (Model, View, Controller)** *(Học phần: SOT355)*
   MVC là mẫu kiến trúc chia ứng dụng Web thành ba thành phần tách biệt: `Model` biểu diễn dữ liệu và ràng buộc hợp lệ, `View` dựng giao diện hiển thị cho người dùng, còn `Controller` tiếp nhận yêu cầu HTTP để điều phối xử lý giữa `Model` và `View`. Dự án `AlprWebMvc` dùng `Models` ánh xạ bảng xe và nhật ký, thư mục `Views` chứa các trang `.cshtml`, còn 12 `Controllers` tiếp nhận thao tác từ trình duyệt để gọi thủ tục SQL Server hoặc dịch vụ nhận diện Python AI.

3. **Thông tư số 58/2020/TT-BCA** *(Học phần: INS360)*
   Đây là văn bản quy phạm pháp luật của Bộ Công an có tiêu đề *"Quy định quy trình cấp, thu hồi đăng ký, biển số phương tiện giao thông cơ giới đường bộ"*, chuẩn hóa hệ biển số 5 chữ số cấp trước ngày 15/08/2023. Trong hệ thống ALPR, bộ hậu xử lý kiểm tra quy tắc seri gồm 1 chữ cái ghép 1 chữ số cho mô tô hoặc 1 chữ cái cho ô tô theo Thông tư này để chuẩn hóa các biển số dạng `79-N2 ***34` hoặc `79A-***39`.

4. **Thông tư số 24/2023/TT-BCA** *(Học phần: INS360)*
   Đây là văn bản quy phạm pháp luật của Bộ Công an có tiêu đề *"Quy định về cấp, thu hồi đăng ký, biển số xe cơ giới"* (có hiệu lực từ ngày 15/08/2023), quản lý biển số theo mã định danh chủ xe và áp dụng seri 2 chữ cái liên tiếp cho xe mô tô đăng ký mới. Bộ hậu xử lý FSM của hệ thống hỗ trợ song song chuẩn biển định danh seri 2 chữ cái (ví dụ `79-AA ***45`) cùng hệ biển cũ để nhận diện cả xe sinh viên đăng ký mới lẫn xe đăng ký từ các năm trước.

---

## Phần 2. Cơ sở dữ liệu & MS SQL Server 2025 (`17.0.1000.7`) (08 mục)

5. **Dạng chuẩn 3NF (Third Normal Form)** *(Học phần: INS330)*
   Một lược đồ quan hệ đạt dạng chuẩn 3NF khi đã đạt 2NF và mọi thuộc tính không khóa đều phụ thuộc trực tiếp vào khóa chính, không có thuộc tính không khóa nào phụ thuộc bắc cầu qua một thuộc tính không khóa khác. Cơ sở dữ liệu `DB_NhanDienBienSo` tách thành 08 bảng chuẩn 3NF (`LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa`, `LichSuSuaBienSo`) để không lưu lặp tên bãi xe, hệ số chiếm chỗ hay họ tên nhân viên trên từng dòng nhật ký qua cổng.

6. **Dạng chuẩn BCNF (Boyce-Codd Normal Form)** *(Học phần: INS330)*
   BCNF là dạng chuẩn chặt hơn 3NF, yêu cầu với mọi phụ thuộc hàm không tầm thường `X -> Y` trên lược đồ quan hệ thì vế trái `X` bắt buộc phải là một siêu khóa của bảng. Trong cả 08 bảng của `DB_NhanDienBienSo`, mọi cột định danh ngoài khóa chính như `TenDangNhap`, `DienThoai` (`NhanVien`) hay `BienSoDangKy` (`PhuongTienDangKy`) đều được khai báo ràng buộc `UNIQUE`, giúp lược đồ thỏa mãn đồng thời 3NF và BCNF.

7. **Cây B-Tree và cấu trúc vật lý B+Tree trên SQL Server** *(Học phần: INS326 & INS339)*
   Cây B-Tree lý thuyết cho phép lưu dữ liệu ở cả nút trong lẫn nút lá, trong khi SQL Server cài đặt vật lý các chỉ mục rowstore theo cấu trúc cây B+ (`B+Tree`): nút gốc và nút trung gian chỉ giữ khóa dẫn đường, còn toàn bộ con trỏ dòng dữ liệu nằm tại tầng trang lá nối với nhau bằng danh sách liên kết kép giúp tra cứu điểm `O(log D)` và quét khoảng thời gian tuần tự rất nhanh. Trong `DB_NhanDienBienSo`, chỉ mục `IX_NhatKyVaoRa_ThoiGianQuaCong` tận dụng dải trang lá liên kết kép của `B+Tree` để lọc nhanh nhật ký theo mốc `tuThoiGian` và `denThoiGian`.

8. **Chỉ mục phủ Covering Index (`INCLUDE`) và chỉ mục có bộ lọc Filtered Index** *(Học phần: INS339)*
   Covering Index dùng mệnh đề `INCLUDE` đính kèm thêm các cột không khóa ngay tại trang lá của cây `B+Tree` để truy vấn đọc đủ cột mà không cần tra ngược bảng gốc (`Key Lookup`), còn Filtered Index dùng mệnh đề `WHERE` để chỉ đánh chỉ mục trên tập con bản ghi thỏa điều kiện. Hệ thống dùng 03 chỉ mục phủ như `IX_NhatKyVaoRa_DoiSanhBienSo` để tìm lượt vào mở trong mili-giây và 01 Filtered Index `IX_DanhSachDen_DangKichHoat` (`WHERE DangKichHoat = 1`) để giữ cây chỉ mục danh sách đen nhỏ gọn.

9. **Trigger và hai bảng ảo `inserted`, `deleted`** *(Học phần: INS339)*
   Trigger là thủ tục tự động kích hoạt khi có lệnh `INSERT`, `UPDATE` hoặc `DELETE` trên bảng, sử dụng hai bảng ảo tập hợp `inserted` (chứa các dòng mới) và `deleted` (chứa các dòng cũ) ngay trong giao dịch để kiểm tra ràng buộc liên bảng hoặc gọi `ROLLBACK TRAN` khi vi phạm. Hệ thống cài đặt 03 Trigger (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`) đọc `inserted` và `deleted` để tự cộng trừ chỗ đỗ quy đổi, kiểm soát trần xe điện PCCC và chặn cấp đăng ký cho xe thuộc danh sách đen.

10. **Thủ tục lưu trữ (Stored Procedure)** *(Học phần: INS339 & SOT355)*
    Stored Procedure là chương trình T-SQL được biên dịch và lưu kế hoạch thực thi sẵn trên máy chủ CSDL, cho phép đóng gói giao dịch nhiều bước, bắt lỗi `TRY/CATCH` và trả về một hoặc nhiều bảng kết quả trong một lần gọi. Tệp `DB_NhanDienBienSo.sql` cung cấp 47 Stored Procedures gồm 40 thủ tục CRUD chuẩn cho 08 bảng, 01 thủ tục lọc cổng theo khu vực và 06 thủ tục nghiệp vụ cổng, thống kê như `sp_GhiNhanVaDoiSanhVaoRa` và `sp_SuaBienSoThuCong`.

11. **Hàm người dùng định nghĩa (UDF, User-Defined Function)** *(Học phần: INS339)*
    UDF là hàm T-SQL nhận tham số đầu vào để tính toán và trả về một giá trị vô hướng hoặc một bảng kết quả (không sửa đổi trực tiếp dữ liệu bảng), cho phép nhúng ngay vào mệnh đề `SELECT`, `WHERE` hoặc `FROM`. Hệ thống xây dựng 03 hàm UDF gồm `fn_ChuanHoaChuoiBienSo` (lược bỏ dấu gạch, chấm), `fn_TinhKhoangCachLevenshtein` (tính khoảng cách chỉnh sửa chuỗi) và `fn_DanhSachXeDangTrongBai` (trả về bảng xe đang đỗ kèm số phút lưu trú).

12. **Phân quyền theo vai trò RBAC (`ROLE`, `GRANT`, `DENY`)** *(Học phần: INS339)*
    RBAC (Role-Based Access Control) là cơ chế quản lý quyền truy cập theo nhóm chức danh qua đối tượng `ROLE`, dùng `GRANT` để cấp quyền cần thiết và dùng `DENY` với mức ưu tiên phủ quyết cao hơn `GRANT` để khóa các thao tác nhạy cảm. Trong `DB_NhanDienBienSo.sql`, nhóm `Role_NhanVienTrucCong` chỉ được `GRANT EXECUTE` các thủ tục trực cổng và bị khóa bằng `DENY DELETE` trên `NhatKyVaoRa` cùng `DENY UPDATE, DELETE` trên `LichSuSuaBienSo`.

---

## Phần 3. Ứng dụng Web `.NET 10`, Giao thức Tích hợp & Triển khai (07 mục)

13. **Giao diện dựng phía máy chủ Razor Views (`.cshtml`)** *(Học phần: SOT347 & SOT355)*
    Razor Views là công nghệ dựng trang Web phía máy chủ (Server-Side Rendering) của ASP.NET Core, kết hợp cú pháp C# kiểm tra kiểu lúc biên dịch với HTML5, CSS3 và Bootstrap 5 để trả trang HTML về trình duyệt. Dự án `AlprWebMvc` dùng các tệp `.cshtml` cùng Bootstrap 5 và Chart.js cục bộ để hiển thị màn hình trực cổng, tra cứu nhật ký, hậu kiểm `AuditLog.cshtml`, biểu đồ PCCC và 06 danh mục CRUD.

14. **Truy cập dữ liệu lai EF Core 10 (`FromSqlRaw`) và `SqlDataReader`** *(Học phần: SOT355 & INS339)*
    Entity Framework Core 10 là thư viện ánh xạ đối tượng quan hệ của `.NET 10` hỗ trợ gọi thủ tục lưu trữ kèm `SqlParameter` qua `FromSqlRaw` và `ExecuteSqlRawAsync`, còn `SqlDataReader` là bộ đọc luồng bản ghi tuần tự hỗ trợ đọc nhiều tập kết quả liên tiếp qua `NextResultAsync`. Lớp `AlprSqlRepository` dùng EF Core 10 (`AppDbContext`) cho 06 danh mục CRUD, đăng nhập và lịch sử sửa tay, đồng thời dùng `SqlDataReader` cho thủ tục đối sánh cổng và thống kê đa bảng `sp_ThongKeKhungGioQuaTaiVaPCCC`.

15. **Phiên xác thực Cookie và hàm băm mật khẩu SHA-256** *(Học phần: SOT355 & NEC329)*
    SHA-256 là hàm băm mật mã một chiều chuyển mật khẩu thành chuỗi cố định 256-bit (64 ký tự hex) không thể dịch ngược, còn Cookie xác thực lưu thẻ phiên đã ký mã hóa trên trình duyệt để đính kèm định danh và vai trò trong các yêu cầu HTTP tiếp theo. `AccountController` băm mật khẩu đăng nhập bằng SHA-256 đối chiếu với cột `MatKhauBam` của bảng `NhanVien`, sau đó cấp Cookie phiên 8 giờ chứa vai trò `Admin`, `Guard` hoặc `SecuritySupervisor` cho bộ lọc `[Authorize]`.

16. **Khung dịch vụ Web Python FastAPI** *(Học phần: SOT331 & NEC329)*
    FastAPI là khung phát triển dịch vụ Web API trên Python dựa trên chuẩn ASGI và kiểm tra kiểu dữ liệu đầu vào, đầu ra tự động, phù hợp để đóng gói các mô hình nhận diện thị giác máy tính thành dịch vụ độc lập. Trong hệ thống ALPR, ứng dụng FastAPI lắng nghe tại `http://127.0.0.1:8000` và cung cấp 04 điểm cuối gồm `GET /health`, `POST /api/v1/recognize`, `POST /api/v1/recognize-video` và `POST /api/v1/benchmark`.

17. **Giao thức tích hợp HTTP REST và định dạng JSON** *(Học phần: NEC329 & SOT355)*
    HTTP REST là kiểu giao tiếp khách, chủ không lưu trạng thái qua các phương thức chuẩn như `GET`, `POST`, còn JSON là định dạng văn bản nhẹ biểu diễn dữ liệu có cấu trúc dạng cặp khóa và giá trị độc lập ngôn ngữ lập trình. Lớp `AlprAiClient` của ứng dụng Web `.NET 10` (`:5000`) gửi ảnh hoặc video qua `HTTP POST` sang dịch vụ Python FastAPI (`:8000`) và nhận chuỗi JSON chứa biển số sau FSM, màu xe HSV, độ tin cậy và độ trễ xử lý.

18. **Mã hóa dữ liệu nhị phân sang chuỗi Base64** *(Học phần: NEC329 & SOT320)*
    Base64 là quy tắc mã hóa chuyển mỗi nhóm 3 byte dữ liệu nhị phân (24 bit) thành 4 ký tự ASCII in được, giúp nhúng an toàn tệp ảnh nhỏ vào bên trong văn bản JSON mà không bị lỗi ký tự điều khiển. Dịch vụ Python AI mã hóa ảnh toàn cảnh đã khoanh khung và ảnh cắt biển số JPEG sang chuỗi Base64 trong gói JSON trả về để `GateMonitorController` giải mã lưu thành tệp `.jpg` dưới `wwwroot/uploads/plates`.

19. **Bộ giao thức TCP/IP, phân giải tên miền DNS và đường hầm Cloudflare Tunnel** *(Học phần: NEC329)*
    Địa chỉ IP định danh trạm mạng còn giao thức TCP đảm bảo truyền luồng dữ liệu tin cậy qua từng cổng số hiệu, trong khi DNS phân giải tên miền thành địa chỉ IP và Cloudflare Tunnel thiết lập kết nối mã hóa chiều đi ra biên mạng mà không cần mở cổng tường lửa router. Trong hệ thống ALPR, ba tiến trình Web .NET 10, Python FastAPI và SQL Server giao tiếp cục bộ qua TCP/IP tại 127.0.0.1 (:5000, :8000, :1433), còn khi giám sát từ xa tiến trình cloudflared kết hợp DNS tên miền .id.vn chỉ ánh xạ cổng :5000 qua HTTPS và giữ cô lập cổng :8000 cùng :1433.

---

## Phần 4. Thị giác Máy tính & Giải thuật Tự cài đặt (14 mục)

20. **Bộ máy suy luận ONNX Runtime CPU** *(Học phần: NEC321 & SOT331)*
    ONNX Runtime là thư viện thực thi mô hình học sâu đa nền tảng theo định dạng chuẩn mở `.onnx`, cho phép chạy suy luận trực tiếp trên vi xử lý CPU phổ thông mà không bắt buộc trang bị card đồ họa GPU rời. Tầng dịch vụ Python 3.11 dùng ONNX Runtime CPU nạp hai tệp trọng số huấn luyện sẵn gồm `yolo-v9-t-384-license-plate-end2end` và `cct-xs-v2-global-model`, đạt độ trễ trung bình 29,6 đến 52,0 ms mỗi ảnh.

21. **Thư viện thị giác máy tính OpenCV** *(Học phần: SOT320 & INS335)*
    OpenCV là thư viện mã nguồn mở xử lý ảnh và video số, biểu diễn mỗi khung hình thành mảng nhiều chiều `NumPy` để tính toán nhanh các phép biến đổi không gian màu, lọc biên và biến đổi hình học. Mô-đun `alpr_ai_service` dùng OpenCV để giải mã ảnh và video (`cv2.VideoCapture`), cắt vùng biển số, đổi hệ màu xám/HSV, dò biên Canny, tra bảng sáng `cv2.LUT` và vẽ khung kết quả.

22. **Nhận dạng ký tự quang học (OCR, Optical Character Recognition)** *(Học phần: SOT331 & INS335)*
    OCR là kỹ thuật thị giác máy tính chuyển đổi hình ảnh chứa chữ in hoặc chữ viết thành chuỗi mã ký tự văn bản kèm điểm ước lượng độ tin cậy để máy tính có thể lưu trữ, tìm kiếm và so khớp. Lớp `OnnxPlateOcr` bọc mô hình `cct-xs-v2-global-model` đọc trực tiếp ảnh cắt biển số Việt Nam cả loại 1 dòng (ô tô) lẫn 2 dòng (xe mô tô) thành chuỗi ký tự thô `BienSoOCRGoc` trước khi đưa qua FSM.

23. **Bộ đệm vòng dung lượng 1 (`FrameRingBuffer`)** *(Học phần: INS326)*
    Bộ đệm vòng dung lượng 1 là cấu trúc hàng đợi chỉ cấp phát đúng một ô nhớ tham chiếu kèm khóa đồng bộ luồng `threading.Lock`, trong đó khung hình mới đẩy vào sẽ ghi đè ngay lên khung hình cũ chưa kịp xử lý để tránh trễ hàng đợi tích lũy. Lớp `FrameRingBuffer` cài đặt hai phương thức `push_frame` và `pop_latest` với thời gian và bộ nhớ phụ `O(1)`, cung cấp khung hình tức thời trong luồng đọc video cổng `POST /api/v1/recognize-video`.

24. **Bộ lọc gộp phiên biển số (`PlateSessionCooldownFilter`)** *(Học phần: INS326)*
    Đây là cấu trúc bảng băm lưu các biển số đang xuất hiện trong cửa sổ trễ (cooldown 7,0 giây) kết hợp so khớp mờ khoảng cách Levenshtein `d <= 1`, giúp gộp nhiều khung hình liên tiếp của cùng một chiếc xe thành đúng một sự kiện qua cổng có độ tin cậy cao nhất. Lớp `PlateSessionCooldownFilter` hiện thực giao diện `ISessionFilter` và chạy trực tiếp khi người trực cổng tải video lên `/GateMonitor` (lấy mẫu ~3 FPS), ngăn ghi trùng một xe nhiều dòng vào bảng `NhatKyVaoRa`.

25. **Độ chồng lấp khung bao IoU (Intersection over Union)** *(Học phần: SOT320 & INS326)*
    IoU là đại lượng hình học đo mức độ trùng nhau giữa hai hình chữ nhật dự đoán, tính bằng tỷ số giữa diện tích phần giao nhau chia cho diện tích phần hợp của hai khung bao (giá trị nằm từ `0` đến `1`). Trong lớp `YoloOnnxPlateDetector`, hàm `compute_iou` tính diện tích giao/hợp theo thời gian `O(1)` để đánh giá xem hai khung phát hiện của mạng YOLOv9-t có đang trỏ vào cùng một biển số xe hay không.

26. **Giải thuật khử khung trùng tham lam (Greedy NMS)** *(Học phần: INS326 & SOT320)*
    Greedy NMS (Non-Maximum Suppression) là giải thuật tham lam sắp xếp các khung dự đoán vượt ngưỡng tin cậy theo thứ tự điểm giảm dần, lặp lại bước giữ khung điểm cao nhất hiện tại và loại bỏ mọi khung còn lại có độ chồng lấp `IoU` với nó vượt ngưỡng cho phép. Hàm `greedy_nms` tự cài trong `YoloOnnxPlateDetector` có độ phức tạp `O(M log M + M^2)` với ngưỡng tin cậy `0,35` và ngưỡng IoU `0,45`, giúp giữ lại khung bao sát viền biển số nhất.

27. **Không gian màu HSV (Hue, Saturation, Value)** *(Học phần: INS335 & SOT320)*
    HSV biểu diễn màu sắc qua ba kênh tách biệt gồm góc sắc độ màu `H`, độ bão hòa màu `S` và cường độ sáng `V`, giúp phân loại màu vật thể ổn định hơn hệ màu RGB khi ánh nắng hoặc đèn cổng thay đổi độ sáng. Hàm `extract_core_hsv_color` lấy mẫu dải thân xe ngay phía trên khung biển số và tính trung vị ba kênh `H, S, V` để xếp vào 7 nhóm màu sơn (`Đen`, `Xám`, `Bạc`, `Trắng`, `Đỏ`, `Vàng`, `Xanh`) phục vụ đối sánh chống tráo biển lớp 3.

28. **Phương sai Laplacian đo độ sắc nét ảnh** *(Học phần: INS335)*
    Toán tử Laplacian rời rạc đo độ biến thiên mức sáng cục bộ bằng cách lấy mức xám tại mỗi điểm ảnh nhân 4 trừ đi tổng mức xám của 4 điểm ảnh lân cận (trên, dưới, trái, phải), sau đó tính phương sai trên toàn bộ ma trận kết quả: ảnh sắc nét có rìa nét chữ chênh sáng rõ với nền nên phương sai lớn, còn ảnh mờ nhòe có các điểm ảnh lân cận xấp xỉ nhau nên hiệu số gần 0 và phương sai thấp. Trong `PlatePreprocessor`, hàm `estimate_image_condition` tính `cv2.Laplacian(gray, cv2.CV_64F).var()` và gán nhãn ảnh mờ nhòe hoặc bám bùn (`DieuKienAnh = 5`) khi phương sai nhỏ hơn `55,0`.

29. **Nắn nghiêng chiếu ngang trên biên Canny (xoay thẳng biển nghiêng 10 góc)** *(Học phần: INS335 & SOT320)*
    Kỹ thuật này trích bản đồ biên cạnh nhị phân bằng bộ lọc Canny rồi xoay thử ảnh qua tập góc nghiêng rời rạc, tại mỗi góc cộng tổng điểm biên theo từng hàng ngang: khi biển số được xoay nằm ngang thẳng hàng, các hàng chứa chữ có tổng biên rất cao xen kẽ khoảng trống có tổng biên rất thấp làm phương sai mảng tổng hàng đạt cực đại. Hàm `deskew_plate` quét 10 góc xoay `(-15°, -12°, -9°, -6°, -3°, +3°, +6°, +9°, +12°, +15°)` và chỉ xoay nắn ảnh cắt khi phương sai chiếu ngang tăng trên `12%` so với góc gốc `0°`.

30. **Hiệu chỉnh độ sáng Gamma và bảng tra cứu LUT 256 mức** *(Học phần: INS326 & SOT320)*
    Biến đổi Gamma điều chỉnh độ sáng ảnh xám theo công thức lũy thừa `I_out = 255 * (I_in / 255)^gamma`, còn bảng tra cứu LUT (Look-Up Table) tính sẵn kết quả của toàn bộ 256 mức xám `0..255` vào một mảng tĩnh 1 chiều để tra cứu `O(1)` cho từng điểm ảnh thay vì tính hàm mũ lặp lại trên hàng chục nghìn pixel. Lớp `PlatePreprocessor` khởi tạo sẵn hai bảng LUT 256 phần tử gồm `gamma = 0,60` để nâng sáng vùng tối cho ảnh ban đêm (`DieuKienAnh = 2`) và `gamma = 1,55` để nén bớt vùng lóa đèn pha (`DieuKienAnh = 3`).

31. **Máy trạng thái hữu hạn theo vị trí (Positional FSM)** *(Học phần: SOT320 & INS326)*
    Positional FSM là bộ luật duyệt tuần tự từng chỉ số vị trí trên chuỗi ký tự, tại mỗi trạng thái vị trí chỉ cho phép miền chữ số hoặc chữ cái hợp lệ theo văn phạm quy định và ánh xạ sửa các ký tự bị OCR nhận nhầm hình dáng sang đúng miền. Lớp `VnPlateFsmPostProcessor` kiểm tra mã tỉnh (`11..99`), loại 5 chữ cái cấm ở seri (`I, J, O, Q, W`), sửa các lỗi khác miền (`O/D/Q -> 0`, `B <-> 8`, `S <-> 5`, `Z <-> 2/7`), chèn dấu gạch/chấm chuẩn Việt Nam và sinh cặp ứng viên kép ở vị trí thứ 4 giao thoa giữa Thông tư 58 và Thông tư 24.

32. **Quy hoạch động tính khoảng cách chỉnh sửa Levenshtein** *(Học phần: SOT320 & INS326)*
    Khoảng cách Levenshtein là số phép biến đổi đơn ký tự ít nhất (thêm, xóa hoặc thay thế) để biến chuỗi nguồn thành chuỗi đích, được tính bằng quy hoạch động trên hai hàng mảng trượt giúp giảm bộ nhớ phụ từ `O(n * m)` xuống `O(m)`. Giải thuật này được tự cài đồng bộ ở cả hàm Python `levenshtein_dp` (gợi ý Top-3 biển xe đang lưu trú có `d <= 2` cho phím tắt `Alt+1..3`) và hàm T-SQL `fn_TinhKhoangCachLevenshtein` (lưu hàng trạng thái trên mảng 16 byte nhị phân `VARBINARY(16)` để tìm mờ nhật ký và quét danh sách đen `d <= 1`).

33. **Tỷ lệ lỗi ký tự CER và phép thực nghiệm đối chứng Ablation** *(Học phần: INS335)*
    CER (Character Error Rate) là tỷ số giữa tổng khoảng cách Levenshtein của các chuỗi dự đoán so với nhãn chuẩn chia cho tổng số ký tự nhãn chuẩn, còn thực nghiệm Ablation là phương pháp bật, tắt có kiểm soát từng mô-đun xử lý trên cùng tập dữ liệu để đo đóng góp riêng và giới hạn của từng thành phần. Phân hệ `/OcrBenchmark` và Mục 3.7 của báo cáo thực hiện 60 lượt đo Ablation trên bộ 04 điều kiện ảnh tạo từ 15 ảnh biển số thực tế (ban ngày rõ nét, thiếu sáng ban đêm, xoay nghiêng, mờ bẩn che khuất) để định lượng mức cải thiện định dạng của FSM và phản biện lỗi cùng miền ký tự theo chuẩn CLO4.

---

## Phụ lục ghi chú: 06 thuật ngữ đã lược bỏ khỏi báo cáo chính thức
*(Phần ghi nhớ riêng để trả lời khi giảng viên hỏi về sự khác biệt so với bản nháp thiết kế ban đầu)*

1. **`CLAHE` (cân bằng biểu đồ mức xám cục bộ có giới hạn độ tương phản):** Không sử dụng trong luồng tiền xử lý thực tế và đã lược bỏ khỏi báo cáo chính thức để tập trung vào ba bước tự cài đặt gồm phương sai Laplacian, nắn nghiêng chiếu ngang biên Canny 10 góc và bảng tra Gamma LUT 256 mức.
2. **`Integral Image` (Ảnh tích phân phân ngưỡng nhị phân):** Lược bỏ khỏi thuyết minh vì mô hình OCR `cct-xs-v2-global-model` nhận trực tiếp ảnh đa cấp xám/màu thay vì ảnh nhị phân đen trắng.
3. **`Separable Sobel`:** Không sử dụng trong hàm xoay nắn góc nghiêng thực tế của mã nguồn (mã nguồn dùng bộ dò biên Canny kết hợp chiếu ngang).
4. **`2-line crop split` (Cắt đôi biển 2 dòng):** Không cần dùng vì mô hình `cct-xs-v2-global-model` đọc trực tiếp biển số xe máy 2 dòng nguyên khối.
5. **`SignalR`:** Giao diện Web MVC vận hành ổn định qua biểu mẫu `HTTP POST` xác thực đồng bộ, không sử dụng Hub WebSocket SignalR.
6. **`ReactJS / SPA`:** Giao diện Web được xây dựng bằng ASP.NET Core MVC Razor Views (`.cshtml`) đúng đề cương học phần `SOT355`, không tách ứng dụng trang đơn SPA.
