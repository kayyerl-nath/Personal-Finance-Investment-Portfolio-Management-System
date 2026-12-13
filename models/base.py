"""Kelas abstrak dasar untuk semua aset investasi."""

from abc import ABC, abstractmethod

from exceptions.custom_exceptions import InvalidAssetDataError


class InvestmentAsset(ABC):
    """Kontrak dasar yang wajib diikuti oleh setiap jenis aset investasi."""

    def __init__(
        self,
        asset_id: str,
        name: str,
        symbol: str,
        unit_price: float,
        quantity: float,
    ) -> None:
        if not name.strip() or not symbol.strip():
            raise InvalidAssetDataError("Nama dan simbol aset tidak boleh kosong.")
        if unit_price <= 0:
            raise InvalidAssetDataError("Harga per unit harus lebih dari 0.")
        if quantity < 0:
            raise InvalidAssetDataError("Kuantitas aset tidak boleh negatif.")

        self.asset_id = asset_id
        self.name = name.strip()
        self.symbol = symbol.strip().upper()
        self.unit_price = unit_price
        self.quantity = quantity

    @abstractmethod
    def calculate_current_yield(self) -> float:
        """Menghitung imbal hasil (yield) saat ini dalam persentase."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Mengubah objek menjadi dictionary untuk disimpan ke JSON."""

    def get_market_value(self) -> float:
        """Nilai pasar aset = harga per unit x kuantitas."""
        return self.unit_price * self.quantity

    def add_quantity(self, amount: float) -> None:
        """Menambah kuantitas aset (dipakai saat transaksi BUY)."""
        if amount <= 0:
            raise InvalidAssetDataError("Kuantitas tambahan harus lebih dari 0.")
        self.quantity = round(self.quantity + amount, 6)

    def reduce_quantity(self, amount: float) -> None:
        """Mengurangi kuantitas aset (dipakai saat transaksi SELL)."""
        if amount <= 0:
            raise InvalidAssetDataError("Kuantitas yang dijual harus lebih dari 0.")
        if amount > self.quantity + 1e-9:
            raise InvalidAssetDataError(
                f"Kuantitas {self.symbol} tidak mencukupi "
                f"(dimiliki {self.quantity:,.4f}, ingin dijual {amount:,.4f})."
            )
        self.quantity = max(0.0, round(self.quantity - amount, 6))
