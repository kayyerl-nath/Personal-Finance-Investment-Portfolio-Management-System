"""Entry point CLI aplikasi Personal Finance & Investment Portfolio."""

from pathlib import Path

from exceptions.custom_exceptions import DataPersistenceError, PortfolioError
from models.domain import BondAsset, InvestmentPortfolio, StockAsset, User
from models.services import PortfolioService
from storage.persistence import PersistenceManager

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "app_data.json"
SAMPLE_CSV = BASE_DIR / "data" / "sample_transactions.csv"

def input_text(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  Input tidak boleh kosong.")


def input_float(prompt: str) -> float:
    while True:
        try:
            return float(input(prompt).strip())
        except ValueError:
            print("  Input harus berupa angka.")


def input_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("  Input harus berupa bilangan bulat.")


def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title.center(60))
    print("=" * 60)

def show_summary(service: PortfolioService) -> None:
    user = service.user
    portfolio = service.portfolio
    print_header("RINGKASAN PORTOFOLIO")
    print(f"User      : {user.name} ({user.email})")
    print(f"Saldo Kas : Rp{user.cash_balance:,.2f}")
    print(f"Portofolio: {portfolio.name} | PIN: {portfolio.security_pin}")

    print("\nDaftar Aset:")
    print(f"{'Jenis':<10}{'Simbol':<10}{'Harga':>14}{'Qty':>12}{'Nilai':>18}{'Yield':>9}")
    for asset in portfolio.assets:
        kind = "Saham" if isinstance(asset, StockAsset) else "Obligasi"
        print(
            f"{kind:<10}{asset.symbol:<10}{asset.unit_price:>14,.2f}{asset.quantity:>12,.2f}"
            f"{asset.get_market_value():>18,.2f}{asset.calculate_current_yield():>8.2f}%"
        )

    print("\nKomposisi Alokasi:")
    for allocation in portfolio.allocations:
        actual = (allocation.current_value / portfolio.total_value * 100) if portfolio.total_value else 0
        print(
            f"  {allocation.asset_symbol:<10} target {allocation.target_percentage:>6.2f}% | "
            f"aktual {actual:>6.2f}% | nilai Rp{allocation.current_value:,.2f}"
        )
    print(f"  Total target alokasi: {portfolio.get_total_allocation():.2f}%")
    print(f"\nTotal Nilai Portofolio: Rp{portfolio.total_value:,.2f}")


def add_asset_menu(service: PortfolioService) -> None:
    print_header("TAMBAH ASET & ALOKASI")
    print(f"Sisa alokasi tersedia: {100 - service.portfolio.get_total_allocation():.2f}%")
    print("1. Saham\n2. Obligasi")
    choice = input("Pilih jenis aset: ").strip()
    if choice not in ("1", "2"):
        print("Pilihan tidak valid.")
        return

    name = input_text("Nama aset        : ")
    symbol = input_text("Simbol           : ")
    unit_price = input_float("Harga per unit   : ")
    quantity = input_float("Kuantitas        : ")

    if choice == "1":
        dividend = input_float("Dividen/lembar/th: ")
        volatility = input_float("Indeks volatilitas (mis. 0.25): ")
        target = input_float("Target alokasi (%): ")
        service.add_stock(name, symbol, unit_price, quantity, dividend, volatility, target)
    else:
        coupon = input_float("Kupon (% per th) : ")
        face_value = input_float("Nilai nominal    : ")
        maturity = input_int("Tenor (tahun)    : ")
        target = input_float("Target alokasi (%): ")
        service.add_bond(name, symbol, unit_price, quantity, coupon, face_value, maturity, target)


def transaction_menu(service: PortfolioService) -> None:
    print_header("CATAT TRANSAKSI (BUY/SELL)")
    print("Aset tersedia: " + ", ".join(a.symbol for a in service.portfolio.assets))
    symbol = input_text("Simbol aset      : ")
    type_choice = input("Tipe (B=Buy, S=Sell): ").strip().upper()
    if type_choice not in ("B", "S"):
        print("Tipe transaksi tidak valid.")
        return
    transaction_type = "BUY" if type_choice == "B" else "SELL"
    amount = input_float("Nominal (Rp)     : ")
    pin = input("Masukkan PIN     : ").strip()
    service.execute_transaction(pin, transaction_type, symbol, amount)


def import_csv_menu(service: PortfolioService) -> None:
    print_header("IMPOR TRANSAKSI DARI CSV")
    print("Format tiap baris: id,tipe,nominal,tanggal  (contoh: TRX101,BUY,1500000,2026-12-11)")
    path = input(f"Path file CSV [Enter = {SAMPLE_CSV.name}]: ").strip()
    if not path:
        path = str(SAMPLE_CSV)
    print("Aset tersedia: " + ", ".join(a.symbol for a in service.portfolio.assets))
    symbol = input_text("Simbol aset untuk transaksi ini: ")
    service.import_transactions_csv(path, symbol)


def compound_interest_menu(service: PortfolioService) -> None:
    print_header("KALKULATOR BUNGA MAJEMUK")
    principal = input_float("Modal awal (Rp)          : ")
    rate = input_float("Bunga per tahun (%)      : ")
    years = input_int("Lama investasi (tahun)   : ")
    compounds = input_int("Pemajemukan per tahun (mis. 12): ")
    try:
        result = service.simulate_compound_interest(principal, rate, years, compounds)
    except ValueError as error:
        print(f"[GAGAL] {error}")
        return
    print(f"\nNilai akhir   : Rp{result:,.2f}")
    print(f"Total bunga   : Rp{result - principal:,.2f}")


def change_pin_menu(service: PortfolioService) -> None:
    print_header("UBAH SECURITY PIN")
    print(f"PIN saat ini (tersamar): {service.portfolio.security_pin}")
    old_pin = input("PIN lama : ").strip()
    new_pin = input("PIN baru (6 digit angka): ").strip()
    service.change_pin(old_pin, new_pin)


def error_simulation_menu() -> None:
    """Memicu custom exception dengan objek sementara (data asli tidak berubah)."""
    print_header("SIMULASI ERROR HANDLING")
    print("1. InvalidPinError")
    print("2. AllocationLimitExceededError")
    print("3. InsufficientFundsError")
    print("4. InvalidAssetDataError")
    print("5. Jalankan semua")
    choice = input("Pilih simulasi: ").strip()

    def simulate_invalid_pin() -> None:
        portfolio = InvestmentPortfolio("DEMO", "Demo", "123456")
        portfolio.update_security_pin("999999", "654321")

    def simulate_allocation_limit() -> None:
        portfolio = InvestmentPortfolio("DEMO", "Demo", "123456")
        portfolio.add_allocation("AAAA", 70.0)
        portfolio.add_allocation("BBBB", 50.0)

    def simulate_insufficient_funds() -> None:
        user = User("DEMO", "Demo User", "demo@email.com", 1_000_000.0)
        user.withdraw(5_000_000.0)

    def simulate_invalid_asset() -> None:
        BondAsset("DEMO", "Obligasi Demo", "DEMO", -100.0, 10, 5.0, 100_000.0, 5)

    simulations = {
        "1": simulate_invalid_pin,
        "2": simulate_allocation_limit,
        "3": simulate_insufficient_funds,
        "4": simulate_invalid_asset,
    }
    if choice == "5":
        selected = list(simulations.values())
    elif choice in simulations:
        selected = [simulations[choice]]
    else:
        print("Pilihan tidak valid.")
        return

    for simulation in selected:
        try:
            simulation()
        except PortfolioError as error:
            print(f"[DITANGKAP] {type(error).__name__}: {error}")
        else:
            print("Tidak ada error yang terjadi.")
        finally:
            print("  -> Aplikasi tetap berjalan normal.")


def main() -> None:
    try:
        service = PortfolioService(PersistenceManager(DATA_FILE))
    except DataPersistenceError as error:
        print(f"[ERROR] {error}")
        print("Perbaiki atau hapus berkas data/app_data.json lalu jalankan ulang program.")
        return

    menu_actions = {
        "1": show_summary,
        "2": add_asset_menu,
        "3": transaction_menu,
        "4": import_csv_menu,
        "5": compound_interest_menu,
        "6": change_pin_menu,
    }

    try:
        while True:
            print_header("PERSONAL FINANCE & INVESTMENT PORTFOLIO")
            print("1. Lihat Ringkasan Portofolio & Yield")
            print("2. Tambah Aset & Alokasi Baru")
            print("3. Catat Transaksi Investasi (Buy/Sell)")
            print("4. Impor Transaksi dari CSV")
            print("5. Kalkulator Proyeksi Bunga Majemuk")
            print("6. Ubah Security PIN")
            print("7. Simulasi Error Handling (Demo)")
            print("8. Simpan & Keluar")
            choice = input("Pilih menu [1-8]: ").strip()

            if choice in menu_actions:
                menu_actions[choice](service)
            elif choice == "7":
                error_simulation_menu()
            elif choice == "8":
                if service.save():
                    print(f"Data tersimpan di {DATA_FILE}. Sampai jumpa!")
                break
            else:
                print("Pilihan tidak valid, masukkan angka 1-8.")
    except (KeyboardInterrupt, EOFError):
        print("\nProgram dihentikan, menyimpan data...")
        service.save()


if __name__ == "__main__":
    main()
