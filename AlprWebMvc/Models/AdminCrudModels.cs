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
        new("1 - Xe x?ng/d?u (ICE)", "1"), new("2 - Xe ?i?n (EV)", "2"), new("3 - Xe Hybrid", "3"), new("0 - Kh?c / Th? s?", "0")
    };
    public static List<SelectListItem> TrangThaiItems() => new()
    {
        new("1 - ?ang hi?u l?c", "1"), new("0 - H?t h?n / ?? h?y", "0"), new("2 - T?m kh?a ki?m tra", "2")
    };
    public static string NhienLieuText(byte v) => v switch { 1 => "Xăng/dầu", 2 => "Xe điện", 3 => "Hybrid/Khác", _ => "Khác" };
    public static string TrangThaiText(byte v) => v switch { 1 => "?ang hi?u l?c", 0 => "H?t h?n / ?? h?y", 2 => "T?m kh?a ki?m tra", _ => "Kh?c" };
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
