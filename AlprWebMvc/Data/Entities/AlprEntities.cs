using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace AlprWebMvc.Data.Entities;

[Table("LoaiPhuongTien")]
public class LoaiPhuongTienEntity
{
    [Key] public string MaLoaiPT { get; set; } = string.Empty;
    public string TenLoaiPT { get; set; } = string.Empty;
    public byte SoDongBienMacDinh { get; set; }
    public byte HeSoChiemCho { get; set; }
    public string? MoTa { get; set; }
}

[Table("KhuVucBaiXe")]
public class KhuVucBaiXeEntity
{
    [Key] public string MaKhuVuc { get; set; } = string.Empty;
    public string TenKhuVuc { get; set; } = string.Empty;
    public short SucChuaQuyDoi { get; set; }
    public short GioiHanXeDienPCCC { get; set; }
    public short SoChoDangChiem { get; set; }
    public short SoXeDienDangDo { get; set; }
    public byte TrangThaiKhuVuc { get; set; }
}

[Table("CongKiemSoat")]
public class CongKiemSoatEntity
{
    [Key] public string MaCong { get; set; } = string.Empty;
    public string TenCong { get; set; } = string.Empty;
    public byte HuongLan { get; set; }
    public string DiaChiLuonCamera { get; set; } = string.Empty;
    public byte TrangThaiHoatDong { get; set; }
    public string MaKhuVuc { get; set; } = string.Empty;
}

[Table("NhanVien")]
public class NhanVienEntity
{
    [Key] public string MaNV { get; set; } = string.Empty;
    public string HoTen { get; set; } = string.Empty;
    public string DienThoai { get; set; } = string.Empty;
    public string? Email { get; set; }
    public string TenDangNhap { get; set; } = string.Empty;
    public string MatKhauBam { get; set; } = string.Empty;
    public byte VaiTro { get; set; }
    public bool TrangThaiLamViec { get; set; }
}

[Table("PhuongTienDangKy")]
public class PhuongTienDangKyEntity
{
    [Key] public int MaPT { get; set; }
    public string BienSoDangKy { get; set; } = string.Empty;
    public byte DinhDangBien { get; set; }
    public string HoTenNguoiDangKy { get; set; } = string.Empty;
    public string MaSoDinhDanh { get; set; } = string.Empty;
    public string DienThoaiLienHe { get; set; } = string.Empty;
    public string MauSacDangKy { get; set; } = string.Empty;
    public string? NhanHieuXe { get; set; }
    public byte LoaiNhienLieu { get; set; }
    public DateTime NgayHieuLuc { get; set; }
    public DateTime? NgayHetHan { get; set; }
    public byte TrangThaiDangKy { get; set; }
    public string MaLoaiPT { get; set; } = string.Empty;
}

[Table("DanhSachDen")]
public class DanhSachDenEntity
{
    [Key] public int MaDSDen { get; set; }
    public string BienSoCanhBao { get; set; } = string.Empty;
    public byte MucDoCanhBao { get; set; }
    public string LyDoDuaVao { get; set; } = string.Empty;
    public DateTime NgayCapNhat { get; set; }
    public bool DangKichHoat { get; set; }
    public string MaNVTao { get; set; } = string.Empty;
}

[Table("LichSuSuaBienSo")]
public class LichSuSuaBienSoEntity
{
    [Key] public long MaLichSuSua { get; set; }
    public long MaNhatKy { get; set; }
    public string BienSoTruocSua { get; set; } = string.Empty;
    public string BienSoSauSua { get; set; } = string.Empty;
    public string LyDoSua { get; set; } = string.Empty;
    public DateTime ThoiGianSua { get; set; }
    public byte? ThoiGianThaoTacGiay { get; set; }
    public string MaNVSua { get; set; } = string.Empty;
}
