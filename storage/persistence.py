"""Persistensi data aplikasi ke JSON dan pembacaan file CSV."""

import json
from pathlib import Path

from exceptions.custom_exceptions import DataPersistenceError, PortfolioError
from models.base import InvestmentAsset
from models.domain import (
    BondAsset,
    InvestmentPortfolio,
    StockAsset,
    TransactionRecord,
    User,
)


class PersistenceManager:
    """Menyimpan dan memuat state aplikasi dari berkas JSON."""

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    def save_state(
        self,
        user: User,
        portfolio: InvestmentPortfolio,
        transactions: list[TransactionRecord],
    ) -> None:
        data = {
            "user": user.to_dict(),
            "portfolio": portfolio.to_dict(),
            "transactions": [trx.to_dict() for trx in transactions],
        }
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            with self.file_path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except OSError as error:
            raise DataPersistenceError(f"Gagal menyimpan data: {error}") from error

    def load_state(
        self,
    ) -> tuple[User, InvestmentPortfolio, list[TransactionRecord]] | None:
        """Mengembalikan None jika berkas belum ada (aplikasi akan memakai seed data)."""
        if not self.file_path.exists():
            return None

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

            user_data = data["user"]
            user = User(
                user_data["user_id"],
                user_data["name"],
                user_data["email"],
                float(user_data["cash_balance"]),
            )

            portfolio_data = data["portfolio"]
            portfolio = InvestmentPortfolio(
                portfolio_data["portfolio_id"],
                portfolio_data["name"],
                portfolio_data["security_pin"],
            )
            for asset_data in portfolio_data["assets"]:
                portfolio.add_asset(self._asset_from_dict(asset_data))
            for allocation_data in portfolio_data["allocations"]:
                portfolio.add_allocation(
                    allocation_data["asset_symbol"],
                    float(allocation_data["target_percentage"]),
                )
            portfolio.recalculate_total_value()

            transactions: list[TransactionRecord] = []
            for trx_data in data["transactions"]:
                asset = portfolio.get_asset(trx_data["asset_symbol"])
                if asset is None:
                    raise DataPersistenceError(
                        f"Aset {trx_data['asset_symbol']} pada transaksi tidak ditemukan."
                    )
                transactions.append(
                    TransactionRecord(
                        trx_data["transaction_id"],
                        trx_data["transaction_type"],
                        float(trx_data["amount"]),
                        trx_data["timestamp"],
                        user,
                        portfolio,
                        asset,
                    )
                )
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, PortfolioError) as error:
            raise DataPersistenceError(
                f"Berkas {self.file_path.name} rusak/tidak bisa dibaca: {error}"
            ) from error

        return user, portfolio, transactions

    @staticmethod
    def _asset_from_dict(data: dict) -> InvestmentAsset:
        if data["type"] == "STOCK":
            return StockAsset(
                data["asset_id"],
                data["name"],
                data["symbol"],
                float(data["unit_price"]),
                float(data["quantity"]),
                float(data["annual_dividend_per_share"]),
                float(data["volatility_index"]),
            )
        if data["type"] == "BOND":
            return BondAsset(
                data["asset_id"],
                data["name"],
                data["symbol"],
                float(data["unit_price"]),
                float(data["quantity"]),
                float(data["coupon_rate"]),
                float(data["face_value"]),
                int(data["maturity_years"]),
            )
        raise DataPersistenceError(f"Tipe aset tidak dikenal: {data['type']}")

    @staticmethod
    def read_csv_rows(csv_path: Path) -> list[str]:
        """Membaca baris-baris (tidak kosong) dari file CSV transaksi."""
        try:
            with csv_path.open("r", encoding="utf-8") as file:
                return [line.strip() for line in file if line.strip()]
        except OSError as error:
            raise DataPersistenceError(f"Gagal membaca file CSV '{csv_path}': {error}") from error
