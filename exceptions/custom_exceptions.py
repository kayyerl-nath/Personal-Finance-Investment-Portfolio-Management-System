"""Hirarki custom exception untuk aplikasi manajemen portofolio."""


class PortfolioError(Exception):
    """Kelas dasar untuk semua error pada aplikasi portofolio."""


class InvalidPinError(PortfolioError):
    """PIN salah atau format PIN bukan 6 digit angka."""


class InvalidAssetDataError(PortfolioError):
    """Data aset/transaksi tidak valid (harga, kuantitas, dividen, kupon, dll)."""


class AllocationLimitExceededError(PortfolioError):
    """Total alokasi aset portofolio melebihi 100%."""


class InsufficientFundsError(PortfolioError):
    """Saldo kas user tidak mencukupi untuk transaksi beli."""


class DataPersistenceError(PortfolioError):
    """Gagal membaca/menulis berkas JSON atau format CSV rusak."""
