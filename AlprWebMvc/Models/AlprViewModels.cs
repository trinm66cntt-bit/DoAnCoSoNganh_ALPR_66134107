using System.Text.Json.Serialization;

namespace AlprWebMvc.Models;

public class CandidatePlateDto
{
    [JsonPropertyName("plate")]
    public string Plate { get; set; } = string.Empty;

    [JsonPropertyName("distance")]
    public int Distance { get; set; }
}

public class AiRecognizeResponse
{
    [JsonPropertyName("detected")]
    public bool Detected { get; set; }

    [JsonPropertyName("raw_ocr")]
    public string RawOcr { get; set; } = string.Empty;

    [JsonPropertyName("post_processed_plate")]
    public string PostProcessedPlate { get; set; } = string.Empty;

    [JsonPropertyName("final_plate")]
    public string FinalPlate { get; set; } = string.Empty;

    [JsonPropertyName("confidence")]
    public decimal Confidence { get; set; }

    [JsonPropertyName("latency_ms")]
    public int LatencyMs { get; set; }

    [JsonPropertyName("image_condition")]
    public byte ImageCondition { get; set; } = 1;

    [JsonPropertyName("plate_format")]
    public byte PlateFormat { get; set; } = 1;

    [JsonPropertyName("vehicle_type_code")]
    public string VehicleTypeCode { get; set; } = "LP01";

    [JsonPropertyName("fuel_type")]
    public byte FuelType { get; set; } = 1;

    [JsonPropertyName("dominant_color")]
    public string DominantColor { get; set; } = "Kh\u00e1c";

    [JsonPropertyName("dual_candidates")]
    public List<string> DualCandidates { get; set; } = new();

    [JsonPropertyName("top_candidates")]
    public List<CandidatePlateDto> TopCandidates { get; set; } = new();

    [JsonPropertyName("crop_image_base64")]
    public string? CropImageBase64 { get; set; }

    [JsonPropertyName("annotated_image_base64")]
    public string? AnnotatedImageBase64 { get; set; }
}

public class AiVideoEventItem : AiRecognizeResponse
{
    [JsonPropertyName("frame_hits")]
    public int FrameHits { get; set; } = 1;

    [JsonPropertyName("first_seen_sec")]
    public decimal FirstSeenSec { get; set; }

    [JsonPropertyName("last_seen_sec")]
    public decimal LastSeenSec { get; set; }
}

public class AiVideoRecognizeResponse
{
    [JsonPropertyName("total_video_frames")]
    public int TotalVideoFrames { get; set; }

    [JsonPropertyName("sampled_frames")]
    public int SampledFrames { get; set; }

    [JsonPropertyName("detected_frames")]
    public int DetectedFrames { get; set; }

    [JsonPropertyName("deduplicated_count")]
    public int DeduplicatedCount { get; set; }

    [JsonPropertyName("sample_fps")]
    public decimal SampleFps { get; set; } = 3.0m;

    [JsonPropertyName("cooldown_sec")]
    public decimal CooldownSec { get; set; } = 7.0m;

    [JsonPropertyName("latency_ms")]
    public int LatencyMs { get; set; }

    [JsonPropertyName("events")]
    public List<AiVideoEventItem> Events { get; set; } = new();

    [JsonPropertyName("best_annotated_image_base64")]
    public string? BestAnnotatedImageBase64 { get; set; }

    [JsonPropertyName("best_crop_image_base64")]
    public string? BestCropImageBase64 { get; set; }
}

public class GateOption
{
    public string MaCong { get; set; } = string.Empty;
    public string TenCong { get; set; } = string.Empty;
    public byte HuongLan { get; set; }
    public string MaKhuVuc { get; set; } = string.Empty;
}

public class AreaOption
{
    public string MaKhuVuc { get; set; } = string.Empty;
    public string TenKhuVuc { get; set; } = string.Empty;
    public short SucChuaQuyDoi { get; set; }
    public short GioiHanXeDienPCCC { get; set; }
    public short SoChoDangChiem { get; set; }
    public short SoXeDienDangDo { get; set; }
    public byte TrangThaiKhuVuc { get; set; }
}

public class GateEventResult
{
    public long MaNhatKyMoi { get; set; }
    public string BienSoChinhThuc { get; set; } = string.Empty;
    public byte HuongVaoRa { get; set; }
    public byte TrangThaiLuot { get; set; }
    public byte CoCanhBao { get; set; }
    public string ThongDiepKetQua { get; set; } = string.Empty;
    public long? MaLuotVaoDoiUng { get; set; }
    public DateTime? ThoiGianLucVao { get; set; }
    public string? AnhToanCanhLucVao { get; set; }
    public string? AnhBienSoLucVao { get; set; }
}

public class LogRowViewModel
{
    public long MaNhatKy { get; set; }
    public DateTime ThoiGianQuaCong { get; set; }
    public string TenHuong { get; set; } = string.Empty;
    public string? BienSoOCRGoc { get; set; }
    public string? BienSoHauXuLy { get; set; }
    public string BienSoChinhThuc { get; set; } = string.Empty;
    public decimal DoTinCayOCR { get; set; }
    public short DoTreXuLyMs { get; set; }
    public string TenLoaiPT { get; set; } = string.Empty;
    public string NhienLieu { get; set; } = string.Empty;
    public string? MauXeNhanDien { get; set; }
    public string TenCong { get; set; } = string.Empty;
    public string TenKhuVuc { get; set; } = string.Empty;
    public string NhanVienTruc { get; set; } = string.Empty;
    public bool DaSuaTay { get; set; }
    public byte CoCanhBao { get; set; }
    public string DuongDanAnhToanCanh { get; set; } = string.Empty;
    public string? DuongDanAnhBienSo { get; set; }
    public int? KhoangCachLevenshtein { get; set; }
}

public class AuditLogRow
{
    public long MaLichSuSua { get; set; }
    public long MaNhatKy { get; set; }
    public string BienSoTruocSua { get; set; } = string.Empty;
    public string BienSoSauSua { get; set; } = string.Empty;
    public string LyDoSua { get; set; } = string.Empty;
    public DateTime ThoiGianSua { get; set; }
    public byte? ThoiGianThaoTacGiay { get; set; }
    public string MaNVSua { get; set; } = string.Empty;
}

public class OcrConditionStatRow
{
    public byte DieuKienAnh { get; set; }
    public string MoTaDieuKienAnh { get; set; } = string.Empty;
    public int TongSoMau { get; set; }
    public decimal TyLeChinhXacOCRGoc { get; set; }
    public decimal TyLeChinhXacSauHauXuLy { get; set; }
    public int SoCaPhaiSuaTay { get; set; }
    public decimal DoTinCayTrungBinh { get; set; }
    public int DoTreTrungBinhMs { get; set; }
}

public class PcccAreaStatRow
{
    public string MaKhuVuc { get; set; } = string.Empty;
    public string TenKhuVuc { get; set; } = string.Empty;
    public short SucChuaQuyDoi { get; set; }
    public short SoChoDangChiem { get; set; }
    public decimal TyLeLapDayPhanTram { get; set; }
    public short SoXeDienDangDo { get; set; }
    public short GioiHanXeDienPCCC { get; set; }
    public decimal TyLeChiemNguongPCCC { get; set; }
    public string TrangThaiAnToanPCCC { get; set; } = string.Empty;
}

public class GateMonitorPageViewModel
{
    public bool AiOnline { get; set; }
    public string SelectedMaCong { get; set; } = "CONG01";
    public byte SelectedHuongVaoRa { get; set; } = 1;
    public byte SelectedLoaiNhienLieu { get; set; } = 1;
    public string SelectedMaNVTruc { get; set; } = "NV02";
    public bool EnablePreprocess { get; set; } = true;
    public bool EnableFsm { get; set; } = true;
    public int ActiveVehicleCount { get; set; }
    public List<GateOption> Gates { get; set; } = new();
    public List<LogRowViewModel> RecentLogs { get; set; } = new();
    public AiRecognizeResponse? LastAiResult { get; set; }
    public GateEventResult? LastDbResult { get; set; }
    public string? SavedFullImageUrl { get; set; }
    public string? SavedCropImageUrl { get; set; }
    public bool IsVideoUpload { get; set; }
    public int VideoTotalFrames { get; set; }
    public int VideoSampledFrames { get; set; }
    public int VideoDetectedFrames { get; set; }
    public int VideoDeduplicatedTurns { get; set; }
    public int VideoLatencyMs { get; set; }
    public List<(AiVideoEventItem AiEvent, GateEventResult DbEvent)> VideoTurnResults { get; set; } = new();
    public string? ErrorMessage { get; set; }
    public string? StatusMessage { get; set; }
}

public class LogSearchPageViewModel
{
    public string? TuKhoaBienSo { get; set; }
    public DateTime? TuThoiGian { get; set; }
    public DateTime? DenThoiGian { get; set; }
    public byte? HuongVaoRa { get; set; }
    public byte? LoaiNhienLieu { get; set; }
    public byte? CoCanhBao { get; set; }
    public string? MaKhuVuc { get; set; }
    public bool BatTimMoLevenshtein { get; set; }
    public byte NguongKhoangCach { get; set; } = 2;
    public List<AreaOption> Areas { get; set; } = new();
    public List<LogRowViewModel> Logs { get; set; } = new();
}

public class ThongKePageViewModel
{
    public List<OcrConditionStatRow> OcrStats { get; set; } = new();
    public List<PcccAreaStatRow> PcccAreas { get; set; } = new();
}

public class LogDetailModalDto
{
    public long MaNhatKy { get; set; }
    public DateTime ThoiGianQuaCong { get; set; }
    public byte HuongVaoRa { get; set; }
    public string? BienSoOCRGoc { get; set; }
    public string? BienSoHauXuLy { get; set; }
    public string BienSoChinhThuc { get; set; } = string.Empty;
    public decimal DoTinCayOCR { get; set; }
    public byte DieuKienAnh { get; set; }
    public short DoTreXuLyMs { get; set; }
    public string? MauXeNhanDien { get; set; }
    public byte CoCanhBao { get; set; }
    public bool DaSuaTay { get; set; }
    public string DuongDanAnhToanCanh { get; set; } = string.Empty;
    public string? DuongDanAnhBienSo { get; set; }
    public DateTime? LinkedEntryTime { get; set; }
    public string? LinkedEntryFullImage { get; set; }
    public string? LinkedEntryPlateImage { get; set; }
    public List<AuditLogRow> AuditTrail { get; set; } = new();
}