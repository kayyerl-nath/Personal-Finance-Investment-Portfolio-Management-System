"""Model domain: aset turunan, alokasi, portofolio, user, dan transaksi."""

import csv

from exceptions.custom_exceptions import (
    AllocationLimitExceededError,
    DataPersistenceError,
    InsufficientFundsError,
    InvalidAssetDataError,
    InvalidPinError,
)
from models.base import InvestmentAsset

class StockAsset(InvestmentAsset):
    """Aset saham."""

    def __init__(
        self,
        asset_id: str,
        name: str,
        symbol: str,
        unit_price: float,
        quantity: float,
        annual_dividend_per_share: float,
        volatility_index: float,
    ) -> None:
        super().__init__(asset_id, name, symbol, unit_price, quantity)
        if annual_dividend_per_share < 0:
            raise InvalidAssetDataError("Dividen per lembar tidak boleh negatif.")
        if volatility_index < 0:
            raise InvalidAssetDataError("Indeks volatilitas tidak boleh negatif.")
        self.annual_dividend_per_share = annual_dividend_per_share
        self.volatility_index = volatility_index

    def calculate_current_yield(self) -> float:
        return (self.annual_dividend_per_share / self.unit_price) * 100

    def to_dict(self) -> dict:
        return {
            "type": "STOCK",
            "asset_id": self.asset_id,
            "name": self.name,
            "symbol": self.symbol,
            "unit_price": self.unit_price,
            "quantity": self.quantity,
            "annual_dividend_per_share": self.annual_dividend_per_share,
            "volatility_index": self.volatility_index,
        }


class BondAsset(InvestmentAsset):
    """Aset obligasi."""

    def __init__(
        self,
        asset_id: str,
        name: str,
        symbol: str,
        unit_price: float,
        quantity: float,
        coupon_rate: float,
        face_value: float,
        maturity_years: int,
    ) -> None:
        super().__init__(asset_id, name, symbol, unit_price, quantity)
        if coupon_rate <= 0:
            raise InvalidAssetDataError("Kupon obligasi harus lebih dari 0.")
        if face_value <= 0:
            raise InvalidAssetDataError("Nilai nominal obligasi harus lebih dari 0.")
        if maturity_years <= 0:
            raise InvalidAssetDataError("Tenor obligasi harus lebih dari 0 tahun.")
        self.coupon_rate = coupon_rate
        self.face_value = face_value
        self.maturity_years = maturity_years

    def calculate_current_yield(self) -> float:
        return ((self.coupon_rate / 100 * self.face_value) / self.unit_price) * 100

    def to_dict(self) -> dict:
        return {
            "type": "BOND",
            "asset_id": self.asset_id,
            "name": self.name,
            "symbol": self.symbol,
            "unit_price": self.unit_price,
            "quantity": self.quantity,
            "coupon_rate": self.coupon_rate,
            "face_value": self.face_value,
            "maturity_years": self.maturity_years,
        }

class AssetAllocation:
    """Alokasi target sebuah aset di dalam portofolio."""

    def __init__(
        self, asset_symbol: str, target_percentage: float, current_value: float
    ) -> None:
        self.asset_symbol = asset_symbol
        self.target_percentage = target_percentage
        self.current_value = current_value

    def to_dict(self) -> dict:
        return {
            "asset_symbol": self.asset_symbol,
            "target_percentage": self.target_percentage,
            "current_value": self.current_value,
        }

class InvestmentPortfolio:
    """Portofolio investasi yang memiliki daftar aset dan alokasinya."""

    MAX_ALLOCATION = 100.0

    def __init__(self, portfolio_id: str, name: str, security_pin: str) -> None:
        if not self.is_valid_pin_format(security_pin):
            raise InvalidPinError("PIN harus tepat 6 digit angka.")
        self.portfolio_id = portfolio_id
        self.name = name
        self.assets: list[InvestmentAsset] = []
        self.__allocations: list[AssetAllocation] = []
        self.__total_value: float = 0.0
        self.__security_pin: str = security_pin

    @property
    def total_value(self) -> float:
        return self.__total_value

    @total_value.setter
    def total_value(self, value: float) -> None:
        raise AttributeError(
            "total_value terkunci, hanya bisa diperbarui lewat recalculate_total_value()."
        )

    def __set_total_value(self, value: float) -> None:
        """Setter privat yang tervalidasi (menolak nilai negatif)."""
        if value < 0:
            raise InvalidAssetDataError("Total nilai portofolio tidak boleh negatif.")
        self.__total_value = value

    def recalculate_total_value(self) -> None:
        """Hitung ulang total nilai portofolio dan nilai setiap alokasi."""
        for allocation in self.__allocations:
            allocation.current_value = self.__market_value_of(allocation.asset_symbol)
        self.__set_total_value(sum(asset.get_market_value() for asset in self.assets))

    @property
    def security_pin(self) -> str:
        """PIN asli tidak pernah dikembalikan, hanya versi tersamar."""
        return "******"

    def verify_pin(self, pin: str) -> bool:
        return pin == self.__security_pin

    def update_security_pin(self, old_pin: str, new_pin: str) -> None:
        if not self.verify_pin(old_pin):
            raise InvalidPinError("PIN lama salah.")
        if not self.is_valid_pin_format(new_pin):
            raise InvalidPinError("PIN baru harus tepat 6 digit angka.")
        self.__security_pin = new_pin

    @staticmethod
    def is_valid_pin_format(pin: str) -> bool:
        return len(pin) == 6 and pin.isdigit()

    def add_asset(self, asset: InvestmentAsset) -> None:
        if self.get_asset(asset.symbol) is not None:
            raise InvalidAssetDataError(f"Aset dengan simbol {asset.symbol} sudah ada.")
        self.assets.append(asset)
        self.recalculate_total_value()

    def get_asset(self, symbol: str) -> InvestmentAsset | None:
        for asset in self.assets:
            if asset.symbol == symbol.strip().upper():
                return asset
        return None

    def __market_value_of(self, symbol: str) -> float:
        asset = self.get_asset(symbol)
        return asset.get_market_value() if asset else 0.0

    @property
    def allocations(self) -> list[AssetAllocation]:
        """Mengembalikan salinan list agar list asli tidak diubah dari luar."""
        return list(self.__allocations)

    def get_total_allocation(self) -> float:
        return sum(a.target_percentage for a in self.__allocations)

    def add_allocation(self, asset_symbol: str, target_percentage: float) -> None:
        """Objek AssetAllocation dibuat di dalam portofolio (composition)."""
        symbol = asset_symbol.strip().upper()
        if target_percentage <= 0:
            raise InvalidAssetDataError("Persentase alokasi harus lebih dari 0.")
        if any(a.asset_symbol == symbol for a in self.__allocations):
            raise InvalidAssetDataError(f"Alokasi untuk {symbol} sudah ada.")
        new_total = self.get_total_allocation() + target_percentage
        if new_total > self.MAX_ALLOCATION:
            raise AllocationLimitExceededError(
                f"Total alokasi menjadi {new_total:.2f}% (maksimal 100%). "
                f"Sisa alokasi tersedia: "
                f"{self.MAX_ALLOCATION - self.get_total_allocation():.2f}%."
            )
        allocation = AssetAllocation(symbol, target_percentage, self.__market_value_of(symbol))
        self.__allocations.append(allocation)

    @staticmethod
    def calculate_compound_interest(
        principal: float,
        annual_rate: float,
        years: int,
        compounds_per_year: int = 12,
    ) -> float:
        """Proyeksi bunga majemuk A = P(1 + r/n)^(n*t), annual_rate dalam persen."""
        if principal < 0 or annual_rate < 0 or years < 0:
            raise ValueError("Modal, bunga, dan tahun tidak boleh negatif.")
        if compounds_per_year <= 0:
            raise ValueError("Frekuensi pemajemukan per tahun harus lebih dari 0.")
        rate = annual_rate / 100
        return principal * (1 + rate / compounds_per_year) ** (compounds_per_year * years)

    def to_dict(self) -> dict:
        return {
            "portfolio_id": self.portfolio_id,
            "name": self.name,
            "security_pin": self.__security_pin,
            "total_value": self.__total_value,
            "assets": [asset.to_dict() for asset in self.assets],
            "allocations": [a.to_dict() for a in self.__allocations],
        }

class User:
    """Pengguna aplikasi dengan saldo kas terenkapsulasi."""

    def __init__(self, user_id: str, name: str, email: str, cash_balance: float = 0.0) -> None:
        if cash_balance < 0:
            raise ValueError("Saldo kas awal tidak boleh negatif.")
        self.user_id = user_id
        self.name = name
        self.email = email
        self.__cash_balance = cash_balance

    @property
    def cash_balance(self) -> float:
        return self.__cash_balance

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Jumlah setoran harus lebih dari 0.")
        self.__cash_balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Jumlah penarikan harus lebih dari 0.")
        if amount > self.__cash_balance:
            raise InsufficientFundsError(
                f"Saldo kas tidak mencukupi (saldo Rp{self.__cash_balance:,.2f}, "
                f"dibutuhkan Rp{amount:,.2f})."
            )
        self.__cash_balance -= amount

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "cash_balance": self.__cash_balance,
        }


class TransactionRecord:
    """Catatan transaksi yang mengagregasi User, Portfolio, dan Asset."""

    VALID_TYPES = ("BUY", "SELL")

    def __init__(
        self,
        transaction_id: str,
        transaction_type: str,
        amount: float,
        timestamp: str,
        user: User,
        portfolio: InvestmentPortfolio,
        asset: InvestmentAsset,
    ) -> None:
        if transaction_type not in self.VALID_TYPES:
            raise InvalidAssetDataError("Tipe transaksi harus BUY atau SELL.")
        if amount <= 0:
            raise InvalidAssetDataError("Nominal transaksi harus lebih dari 0.")
        self.transaction_id = transaction_id
        self.transaction_type = transaction_type
        self.amount = amount
        self.timestamp = timestamp
        self.user = user
        self.portfolio = portfolio
        self.asset = asset

    @classmethod
    def from_csv_row(
        cls,
        row: str,
        user: User,
        portfolio: InvestmentPortfolio,
        asset: InvestmentAsset,
    ) -> "TransactionRecord":
        """Alternative constructor dari baris CSV: 'TRX001,BUY,1500000,2026-12-11'."""
        parts = [part.strip() for part in next(csv.reader([row]))]
        if len(parts) != 4:
            raise DataPersistenceError("Format baris CSV harus: id,tipe,nominal,tanggal.")
        transaction_id, transaction_type, amount_text, timestamp = parts
        try:
            amount = float(amount_text)
        except ValueError as error:
            raise DataPersistenceError(f"Nominal '{amount_text}' bukan angka.") from error
        return cls(transaction_id, transaction_type.upper(), amount, timestamp, user, portfolio, asset)

    def to_dict(self) -> dict:
        return {
            "transaction_id": self.transaction_id,
            "transaction_type": self.transaction_type,
            "amount": self.amount,
            "timestamp": self.timestamp,
            "user_id": self.user.user_id,
            "portfolio_id": self.portfolio.portfolio_id,
            "asset_symbol": self.asset.symbol,
        }
