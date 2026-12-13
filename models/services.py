"""Logika bisnis aplikasi: koordinasi user, portofolio, aset, dan transaksi."""

from datetime import datetime
from pathlib import Path

from exceptions.custom_exceptions import (
    DataPersistenceError,
    InvalidAssetDataError,
    InvalidPinError,
    PortfolioError,
)
from models.base import InvestmentAsset
from models.domain import (
    BondAsset,
    InvestmentPortfolio,
    StockAsset,
    TransactionRecord,
    User,
)
from storage.persistence import PersistenceManager


class PortfolioService:
    """Menghubungkan antarmuka CLI dengan model domain dan penyimpanan."""

    def __init__(self, storage: PersistenceManager) -> None:
        self.storage = storage
        state = self.storage.load_state()
        if state is None:
            print("[INFO] Data belum ada, membuat data awal (seed data)...")
            self.user, self.portfolio, self.transactions = self._create_seed_data()
            self.save()
        else:
            self.user, self.portfolio, self.transactions = state

    @staticmethod
    def register_user(user_id: str, name: str, email: str, cash_balance: float) -> User:
        return User(user_id, name, email, cash_balance)

    @staticmethod
    def create_portfolio(portfolio_id: str, name: str, security_pin: str) -> InvestmentPortfolio:
        return InvestmentPortfolio(portfolio_id, name, security_pin)

    def _create_seed_data(self) -> tuple[User, InvestmentPortfolio, list[TransactionRecord]]:
        user = self.register_user("U001", "Budi Santoso", "budi.santoso@email.com", 50_000_000.0)
        portfolio = self.create_portfolio("P001", "Portofolio Utama", "123456")

        portfolio.add_asset(StockAsset("AST001", "Bank Central Asia", "BBCA", 9_000.0, 500, 270.0, 0.25))
        portfolio.add_asset(StockAsset("AST002", "Telkom Indonesia", "TLKM", 3_500.0, 1_000, 180.0, 0.30))
        portfolio.add_asset(BondAsset("AST003", "Obligasi Negara FR0091", "FR0091", 98_000.0, 50, 6.375, 100_000.0, 10))

        portfolio.add_allocation("BBCA", 40.0)
        portfolio.add_allocation("TLKM", 25.0)
        portfolio.add_allocation("FR0091", 25.0)
        portfolio.recalculate_total_value()

        transactions = [
            TransactionRecord("TRX001", "BUY", 4_500_000.0, "2026-12-01 09:00:00", user, portfolio, portfolio.assets[0]),
            TransactionRecord("TRX002", "BUY", 3_500_000.0, "2026-12-02 10:30:00", user, portfolio, portfolio.assets[1]),
        ]
        return user, portfolio, transactions

    # ------------------------------------------------------------------
    # Persistensi
    # ------------------------------------------------------------------
    def save(self) -> bool:
        try:
            self.storage.save_state(self.user, self.portfolio, self.transactions)
        except DataPersistenceError as error:
            print(f"[GAGAL SIMPAN] {error}")
            return False
        return True

    # ------------------------------------------------------------------
    # Aset & alokasi
    # ------------------------------------------------------------------
    def _next_asset_id(self) -> str:
        return f"AST{len(self.portfolio.assets) + 1:03d}"

    def add_stock(
        self,
        name: str,
        symbol: str,
        unit_price: float,
        quantity: float,
        dividend: float,
        volatility: float,
        target_percentage: float,
    ) -> bool:
        try:
            asset = StockAsset(self._next_asset_id(), name, symbol, unit_price, quantity, dividend, volatility)
        except PortfolioError as error:
            print(f"[GAGAL] {error}")
            return False
        return self._register_asset(asset, target_percentage)

    def add_bond(
        self,
        name: str,
        symbol: str,
        unit_price: float,
        quantity: float,
        coupon_rate: float,
        face_value: float,
        maturity_years: int,
        target_percentage: float,
    ) -> bool:
        try:
            asset = BondAsset(
                self._next_asset_id(), name, symbol, unit_price, quantity, coupon_rate, face_value, maturity_years
            )
        except PortfolioError as error:
            print(f"[GAGAL] {error}")
            return False
        return self._register_asset(asset, target_percentage)

    def _register_asset(self, asset: InvestmentAsset, target_percentage: float) -> bool:
        success = False
        try:
            if asset.quantity <= 0:
                raise InvalidAssetDataError("Kuantitas aset baru harus lebih dari 0.")
            if self.portfolio.get_asset(asset.symbol) is not None:
                raise InvalidAssetDataError(f"Aset dengan simbol {asset.symbol} sudah ada.")
            # Alokasi dicek lebih dulu agar aset tidak masuk jika alokasi ditolak
            self.portfolio.add_allocation(asset.symbol, target_percentage)
            self.portfolio.add_asset(asset)
        except PortfolioError as error:
            print(f"[GAGAL] {error}")
        else:
            success = self.save()
            print(f"[SUKSES] Aset {asset.symbol} dengan alokasi {target_percentage:.2f}% ditambahkan.")
        finally:
            print("[LOG] Sesi penambahan aset ditutup.")
        return success

    # ------------------------------------------------------------------
    # Transaksi
    # ------------------------------------------------------------------
    def _next_transaction_id(self) -> str:
        number = len(self.transactions) + 1
        while self._transaction_exists(f"TRX{number:03d}"):
            number += 1
        return f"TRX{number:03d}"

    def _transaction_exists(self, transaction_id: str) -> bool:
        return any(trx.transaction_id == transaction_id for trx in self.transactions)

    def _get_asset_or_raise(self, symbol: str) -> InvestmentAsset:
        asset = self.portfolio.get_asset(symbol)
        if asset is None:
            raise InvalidAssetDataError(f"Aset dengan simbol '{symbol.upper()}' tidak ditemukan.")
        return asset

    def _apply_transaction(self, record: TransactionRecord) -> None:
        """Memperbarui saldo user dan kuantitas aset sesuai transaksi."""
        units = record.amount / record.asset.unit_price
        if record.transaction_type == "BUY":
            record.user.withdraw(record.amount)
            record.asset.add_quantity(units)
        else:
            record.asset.reduce_quantity(units)
            record.user.deposit(record.amount)
        record.portfolio.recalculate_total_value()

    def execute_transaction(self, pin: str, transaction_type: str, symbol: str, amount: float) -> bool:
        success = False
        try:
            if not self.portfolio.verify_pin(pin):
                raise InvalidPinError("PIN salah, transaksi dibatalkan.")
            asset = self._get_asset_or_raise(symbol)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            record = TransactionRecord(
                self._next_transaction_id(), transaction_type, amount, timestamp,
                self.user, self.portfolio, asset,
            )
            self._apply_transaction(record)
        except PortfolioError as error:
            print(f"[GAGAL] {error}")
        else:
            self.transactions.append(record)
            success = self.save()
            print(f"[SUKSES] Transaksi {record.transaction_id} ({record.transaction_type} "
                  f"{asset.symbol} Rp{amount:,.2f}) berhasil dicatat.")
        finally:
            print("[LOG] Sesi transaksi ditutup.")
        return success

    def import_transactions_csv(self, file_path: str, symbol: str) -> int:
        imported = 0
        try:
            asset = self._get_asset_or_raise(symbol)
            rows = self.storage.read_csv_rows(Path(file_path))
            for row in rows:
                try:
                    record = TransactionRecord.from_csv_row(row, self.user, self.portfolio, asset)
                    if self._transaction_exists(record.transaction_id):
                        raise DataPersistenceError(f"ID {record.transaction_id} sudah pernah dicatat.")
                    self._apply_transaction(record)
                except PortfolioError as error:
                    print(f"  [LEWATI] '{row}' -> {error}")
                else:
                    self.transactions.append(record)
                    imported += 1
                    print(f"  [OK] {record.transaction_id} {record.transaction_type} Rp{record.amount:,.2f}")
        except PortfolioError as error:
            print(f"[GAGAL] Impor dibatalkan: {error}")
        else:
            self.save()
            print(f"[SUKSES] {imported} transaksi berhasil diimpor.")
        finally:
            print("[LOG] Sesi impor CSV ditutup.")
        return imported

    # ------------------------------------------------------------------
    # PIN & bunga majemuk
    # ------------------------------------------------------------------
    def change_pin(self, old_pin: str, new_pin: str) -> bool:
        success = False
        try:
            self.portfolio.update_security_pin(old_pin, new_pin)
        except PortfolioError as error:
            print(f"[GAGAL] {error}")
        else:
            success = self.save()
            print("[SUKSES] PIN berhasil diubah.")
        finally:
            print("[LOG] Sesi ubah PIN ditutup.")
        return success

    @staticmethod
    def simulate_compound_interest(principal: float, annual_rate: float, years: int, compounds_per_year: int) -> float:
        return InvestmentPortfolio.calculate_compound_interest(principal, annual_rate, years, compounds_per_year)
