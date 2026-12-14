using AlprWebMvc.Data.Entities;
using Microsoft.EntityFrameworkCore;

namespace AlprWebMvc.Data;

public class AppDbContext : DbContext
{
    public AppDbContext(DbContextOptions<AppDbContext> options) : base(options)
    {
    }

    public DbSet<LoaiPhuongTienEntity> LoaiPhuongTiens => Set<LoaiPhuongTienEntity>();
    public DbSet<KhuVucBaiXeEntity> KhuVucBaiXes => Set<KhuVucBaiXeEntity>();
    public DbSet<CongKiemSoatEntity> CongKiemSoats => Set<CongKiemSoatEntity>();
    public DbSet<NhanVienEntity> NhanViens => Set<NhanVienEntity>();
    public DbSet<PhuongTienDangKyEntity> PhuongTienDangKys => Set<PhuongTienDangKyEntity>();
    public DbSet<DanhSachDenEntity> DanhSachDens => Set<DanhSachDenEntity>();
    public DbSet<LichSuSuaBienSoEntity> LichSuSuaBienSos => Set<LichSuSuaBienSoEntity>();
}
