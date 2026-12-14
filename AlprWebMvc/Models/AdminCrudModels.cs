using System.ComponentModel.DataAnnotations;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Mvc.Rendering;

namespace AlprWebMvc.Models;

// ===== Dashboard =====
public class HourlyStatRow
{
    public int KhungGio { get; set; }
    public int TongLuotQuaCong { get; set; }
    public int SoLuotVao { get; set; }
    public int SoLuotRa { get; set; }
    public int SoLuotXeDien { get; set; }
    public int SoLuotXeXang { get; set; }
    public decimal? TyLeXeDienPhanTram { get; set; }
    public int? DoTreTrungBinhMs { get; set; }
    public string DanhGiaTaiCong { get; set; } = string.Empty;
}

public class OverstayRow
{
    public long MaNhatKy { get; set; }
    public string BienSoChinhThuc { get; set; } = string.Empty;
    public DateTime ThoiDiemVao { get; set; }
    public int SoGioDaLuuTru { get; set; }
    public string? PhanLoaiPCCC { get; set; }
    public string? TenKhuVuc { get; set; }
    public string? ChuXe { get; set; }
    public string? DienThoaiLienHe { get; set; }
    public string? DuongDanAnhToanCanh { get; set; }
}

public class AbnormalEventRow
{
    public long MaNhatKy { get; set; }
    public DateTime ThoiGianQuaCong { get; set; }
    public string BienSoChinhThuc { get; set; } = string.Empty;
    public string? LoaiBatThuong { get; set; }
    public string? TenCong { get; set; }
    public string? NhanVienTrucCa { get; set; }
    public string? DuongDanAnhToanCanh { get; set; }
    public string? DuongDanAnhBienSo { get; set; }
}

public class DashboardPageViewModel
{
    public DateTime Ngay { get; set; }
    public bool LaNgayMau { get; set; }
    public int NguongQuaTaiGio { get; set; } = 120;
    public int SoGioQuaHan { get; set; } = 24;
    public List<HourlyStatRow> Hourly { get; set; } = new();
    public List<PcccAreaStatRow> Areas { get; set; } = new();
    public List<OverstayRow> Overstays { get; set; } = new();
    public List<AbnormalEventRow> Abnormals { get; set; } = new();
    public string? ErrorMessage { get; set; }

    public int TongLuot => Hourly.Sum(h => h.TongLuotQuaCong);
    public int TongXeDien => Hourly.Sum(h => h.SoLuotXeDien);
    public int TongXeXang => Hourly.Sum(h => h.SoLuotXeXang);
    public int TongCho => Areas.Sum(a => (int)a.SucChuaQuyDoi);
    public int TongChiem => Areas.Sum(a => (int)a.SoChoDangChiem);
    public decimal LapDayPhanTram => TongCho == 0 ? 0 : Math.Round(TongChiem * 100m / TongCho, 1);
    public int TongEvDangDo => Areas.Sum(a => (int)a.SoXeDienDangDo);
    public int TongTranPccc => Areas.Sum(a => (int)a.GioiHanXeDienPCCC);
}

// ===== OCR Benchmark =====
public class AiBenchmarkItemDto
{
    [JsonPropertyName("filename")] public string Filename { get; set; } = string.Empty;
    [JsonPropertyName("detected")] public bool Detected { get; set; }
    [JsonPropertyName("raw_ocr")] public string? RawOcr { get; set; }
    [JsonPropertyName("post_processed_plate")] public string? PostProcessedPlate { get; set; }
    [JsonPropertyName("confidence")] public decimal Confidence { get; set; }
    [JsonPropertyName("latency_ms")] public int LatencyMs { get; set; }
    [JsonPropertyName("image_condition")] public int ImageCondition { get; set; }
    [JsonPropertyName("vehicle_type_code")] public string? VehicleTypeCode { get; set; }
    [JsonPropertyName("plate_format")] public int PlateFormat { get; set; }
}

public class AiBenchmarkResponse
{
    [JsonPropertyName("total")] public int Total { get; set; }
    [JsonPropertyName("detected_count")] public int DetectedCount { get; set; }
    [JsonPropertyName("valid_vn_format_count")] public int ValidVnFormatCount { get; set; }
    [JsonPropertyName("avg_latency_ms")] public decimal AvgLatencyMs { get; set; }
    [JsonPropertyName("items")] public List<AiBenchmarkItemDto> Items { get; set; } = new();
}

public class ConfusionPairRow
{
    public string Pair { get; set; } = string.Empty;
    public string Nguyenhan { get; set; } = string.Empty;
    public string BienPhapKhacPhuc { get; set; } = string.Empty;
}

public class OcrBenchmarkPageViewModel
{
    public bool EnablePreprocess { get; set; } = true;
    public bool EnableFsm { get; set; } = true;
    public bool MaskPlates { get; set; } = true;
    public bool AiOnline { get; set; }
    public AiBenchmarkResponse? Result { get; set; }
    public List<OcrConditionStatRow> OcrStats { get; set; } = new();
    public List<ConfusionPairRow> ConfusionPairs { get; set; } = new();
    public string? ErrorMessage { get; set; }
}

// ===== CRUD =====
public class VehicleTypeOption
{
    public string MaLoaiPT { get; set; } = string.Empty;
    public string TenLoaiPT { get; set; } = string.Empty;
    public byte SoDongBienMacDinh { get; set; }
    public decimal HeSoChiemCho { get; set; }
    public string? MoTa { get; set; }
}

public class StaffOption
{
    public string MaNV { get; set; } = string.Empty;
    public string HoTen { get; set; } = string.Empty;
    public string? VaiTro { get; set; }
    public bool TrangThaiLamViec { get; set; }
}

public class PhuongTienDangKyModel
{
    public int MaPT { get; set; }

    [Required(ErrorMessage = "Nhập biển số đăng ký"), StringLength(15)]
    [Display(Name = "Biển số đăng ký")]
    public string BienSoDangKy { get; set; } = string.Empty;

    [Display(Name = "Định dạng biển")]
    public byte DinhDangBien { get; set; } = 1;

    [Required(ErrorMessage = "Nhập họ tên người đăng ký"), StringLength(100)]
    [Display(Name = "Người đăng ký")]
    public string HoTenNguoiDangKy { get; set; } = string.Empty;

    [StringLength(20)]
    [Display(Name = "Mã số định danh")]
    public string? MaSoDinhDanh { get; set; }

    [StringLength(15)]
    [Display(Name = "Điện thoại")]
    public string? DienThoaiLienHe { get; set; }

    [StringLength(30)]
    [Display(Name = "Màu sắc")]
    public string? MauSacDangKy { get; set; }

    [StringLength(50)]
    [Display(Name = "Nhãn hiệu")]
    public string? NhanHieuXe { get; set; }

    [Display(Name = "Nhiên liệu")]
    public byte LoaiNhienLieu { get; set; } = 1;

    [DataType(DataType.Date)]
    [Display(Name = "Ngày hiệu lực")]
    public DateTime NgayHieuLuc { get; set; } = DateTime.Today;

    [DataType(DataType.Date)]
    [Display(Name = "Ngày hết hạn")]
    public DateTime? NgayHetHan { get; set; }

    [Display(Name = "Trạng thái")]
    public byte TrangThaiDangKy { get; set; } = 1;

    [Required, Display(Name = "Loại phương tiện")]
    public string MaLoaiPT { get; set; } = string.Empty;

    public string? TenLoaiPT { get; set; }

    public static List<SelectListItem> DinhDangBienItems(object? sel = null) => new()
    {
        new("1 - Biển dài 1 dòng", "1"), new("2 - Biển vuông 2 dòng", "2"), new("3 - Biển khác", "3")
    };
    public static List<SelectListItem> NhienLieuItems() => new()
    {
        new("1 - Xe xăng/dầu (ICE)", "1"), new("2 - Xe điện (EV)", "2"), new("3 - Xe Hybrid", "3"), new("0 - Khác / Thô sơ", "0")
    };
    public static List<SelectListItem> TrangThaiItems() => new()
    {
        new("1 - Đang hiệu lực", "1"), new("0 - Hết hạn / Đã hủy", "0"), new("2 - Tạm khóa kiểm tra", "2")
    };
    public static string NhienLieuText(byte v) => v switch { 1 => "Xăng/dầu", 2 => "Xe điện", 3 => "Hybrid/Khác", _ => "Khác" };
    public static string TrangThaiText(byte v) => v switch { 1 => "Đang hiệu lực", 0 => "Hết hạn / Đã hủy", 2 => "Tạm khóa kiểm tra", _ => "Kh?c" };
}

public class DanhSachDenModel
{
    public int MaDSDen { get; set; }

    [Required(ErrorMessage = "Nhập biển số cảnh báo"), StringLength(15)]
    [Display(Name = "Biển số cảnh báo")]
    public string BienSoCanhBao { get; set; } = string.Empty;

    [Display(Name = "Mức độ cảnh báo")]
    public byte MucDoCanhBao { get; set; } = 2;

    [Required(ErrorMessage = "Nhập lý do đưa vào"), StringLength(300)]
    [Display(Name = "Lý do đưa vào")]
    public string LyDoDuaVao { get; set; } = string.Empty;

    [Display(Name = "Đang kích hoạt")]
    public bool DangKichHoat { get; set; } = true;

    [Required, Display(Name = "Nhân viên tạo")]
    public string MaNVTao { get; set; } = string.Empty;

    public string? TenNVTao { get; set; }
    public DateTime? NgayTao { get; set; }

    public static List<SelectListItem> MucDoItems() => new()
    {
        new("1 - Nhắc nhở", "1"), new("2 - Chặn cổng", "2"), new("3 - Khẩn cấp an ninh", "3")
    };
}

// ===== Auth + 4 danh muc (CHECK-aligned) =====
public class LoginViewModel
{
    [Required(ErrorMessage = "Nhập tên đăng nhập"), StringLength(40)]
    [Display(Name = "Tên đăng nhập")]
    public string TenDangNhap { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập mật khẩu"), DataType(DataType.Password)]
    [Display(Name = "Mật khẩu")]
    public string MatKhau { get; set; } = string.Empty;

    public string? ReturnUrl { get; set; }
}

public class LoaiPhuongTienModel
{
    [Required(ErrorMessage = "Nhập mã loại"), StringLength(10)]
    [Display(Name = "Mã loại PT")]
    public string MaLoaiPT { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập tên loại"), StringLength(60)]
    [Display(Name = "Tên loại PT")]
    public string TenLoaiPT { get; set; } = string.Empty;

    [Range(1, 2, ErrorMessage = "Số dòng biển phải là 1 hoặc 2")]
    [Display(Name = "Số dòng biển mặc định")]
    public byte SoDongBienMacDinh { get; set; } = 1;

    [Range(1, 10, ErrorMessage = "Hệ số chiếm chỗ từ 1 đến 10")]
    [Display(Name = "Hệ số chiếm chỗ")]
    public byte HeSoChiemCho { get; set; } = 1;

    [StringLength(200)]
    [Display(Name = "Mô tả")]
    public string? MoTa { get; set; }

    public static List<SelectListItem> SoDongItems() => new()
    {
        new("1 dòng", "1"), new("2 dòng", "2")
    };
}

public class KhuVucBaiXeModel : IValidatableObject
{
    [Required(ErrorMessage = "Nhập mã khu vực"), StringLength(10)]
    [Display(Name = "Mã khu vực")]
    public string MaKhuVuc { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập tên khu vực"), StringLength(100)]
    [Display(Name = "Tên khu vực")]
    public string TenKhuVuc { get; set; } = string.Empty;

    [Range(1, short.MaxValue, ErrorMessage = "Sức chứa quy đổi phải > 0")]
    [Display(Name = "Sức chứa quy đổi")]
    public short SucChuaQuyDoi { get; set; } = 100;

    [Range(0, short.MaxValue, ErrorMessage = "Giới hạn xe điện PCCC phải >= 0")]
    [Display(Name = "Giới hạn xe điện (PCCC)")]
    public short GioiHanXeDienPCCC { get; set; } = 20;

    [Display(Name = "Số chỗ đang chiếm")]
    public short SoChoDangChiem { get; set; }

    [Display(Name = "Số xe điện đang đỗ")]
    public short SoXeDienDangDo { get; set; }

    [Range(0, 2, ErrorMessage = "Trạng thái chỉ nhận 0, 1, 2")]
    [Display(Name = "Trạng thái")]
    public byte TrangThaiKhuVuc { get; set; } = 1;

    public IEnumerable<ValidationResult> Validate(ValidationContext ctx)
    {
        if (GioiHanXeDienPCCC > SucChuaQuyDoi)
            yield return new ValidationResult("Giới hạn xe điện PCCC không được vượt sức chứa quy đổi",
                new[] { nameof(GioiHanXeDienPCCC) });
    }

    public static string TrangThaiText(byte v) => v switch
    {
        0 => "Tạm đóng/Bảo trì", 1 => "Hoạt động bình thường", 2 => "Cảnh báo đầy/PCCC", _ => "?"
    };

    public static List<SelectListItem> TrangThaiItems() => new()
    {
        new("0 - Tạm đóng/Bảo trì", "0"), new("1 - Hoạt động bình thường", "1"), new("2 - Cảnh báo đầy/PCCC", "2")
    };
}

public class CongKiemSoatModel
{
    [Required(ErrorMessage = "Nhập mã cổng"), StringLength(10)]
    [Display(Name = "Mã cổng")]
    public string MaCong { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập tên cổng"), StringLength(100)]
    [Display(Name = "Tên cổng")]
    public string TenCong { get; set; } = string.Empty;

    [Range(1, 3, ErrorMessage = "Hướng làn chỉ nhận 1, 2, 3")]
    [Display(Name = "Hướng làn")]
    public byte HuongLan { get; set; } = 1;

    [Required(ErrorMessage = "Nhập địa chỉ luồng camera"), StringLength(255)]
    [Display(Name = "Địa chỉ luồng camera")]
    public string DiaChiLuonCamera { get; set; } = string.Empty;

    [Range(0, 2, ErrorMessage = "Trạng thái chỉ nhận 0, 1, 2")]
    [Display(Name = "Trạng thái hoạt động")]
    public byte TrangThaiHoatDong { get; set; } = 1;

    [Required(ErrorMessage = "Chọn khu vực"), StringLength(10)]
    [Display(Name = "Khu vực")]
    public string MaKhuVuc { get; set; } = string.Empty;

    public string? TenKhuVuc { get; set; }

    public static string HuongText(byte v) => v switch { 1 => "Chuyên VÀO", 2 => "Chuyên RA", 3 => "Hỗn hợp đảo chiều", _ => "?" };
    public static string TrangThaiText(byte v) => v switch { 0 => "Ngừng hoạt động", 1 => "Trực tuyến (Online)", 2 => "Mất kết nối (Offline)", _ => "?" };

    public static List<SelectListItem> HuongItems() => new()
    {
        new("1 - Chuyên VÀO", "1"), new("2 - Chuyên RA", "2"), new("3 - Hỗn hợp đảo chiều", "3")
    };

    public static List<SelectListItem> TrangThaiItems() => new()
    {
        new("0 - Ngừng hoạt động", "0"), new("1 - Trực tuyến (Online)", "1"), new("2 - Mất kết nối (Offline)", "2")
    };
}

public class NhanVienModel
{
    [Required(ErrorMessage = "Nhập mã nhân viên"), StringLength(10)]
    [Display(Name = "Mã NV")]
    public string MaNV { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập họ tên"), StringLength(80)]
    [Display(Name = "Họ tên")]
    public string HoTen { get; set; } = string.Empty;

    [Required(ErrorMessage = "Nhập điện thoại"), StringLength(15)]
    [Display(Name = "Điện thoại")]
    public string DienThoai { get; set; } = string.Empty;

    [StringLength(100), EmailAddress(ErrorMessage = "Email không hợp lệ")]
    [Display(Name = "Email")]
    public string? Email { get; set; }

    [Required(ErrorMessage = "Nhập tên đăng nhập"), StringLength(40)]
    [Display(Name = "Tên đăng nhập")]
    public string TenDangNhap { get; set; } = string.Empty;

    // SHA-256 hex lowercase; khong hien thi ra view
    public string MatKhauBam { get; set; } = string.Empty;

    [DataType(DataType.Password), StringLength(100)]
    [Display(Name = "Mật khẩu (để trống khi sửa = giữ nguyên)")]
    public string? MatKhauMoi { get; set; }

    [Range(1, 3, ErrorMessage = "Vai trò chỉ nhận 1, 2, 3")]
    [Display(Name = "Vai trò")]
    public byte VaiTro { get; set; } = 2;

    [Display(Name = "Đang làm việc")]
    public bool TrangThaiLamViec { get; set; } = true;

    public static string VaiTroText(byte v) => v switch
    {
        1 => "Quản trị viên (Admin)", 2 => "Bảo vệ trực cổng (Guard)", 3 => "Giám sát an ninh & PCCC", _ => "?"
    };

    public static List<SelectListItem> VaiTroItems() => new()
    {
        new("1 - Quản trị viên (Admin)", "1"),
        new("2 - Bảo vệ trực cổng (Guard)", "2"),
        new("3 - Giám sát an ninh & PCCC (SecuritySupervisor)", "3")
    };
}
