from datetime import datetime


def ask_date(prompt: str) -> str:
    """Ask for a date in a human-friendly DD/MM/YYYY format and return ISO date."""
    while True:
        value = input(prompt).strip()
        try:
            return datetime.strptime(value, '%d/%m/%Y').date().isoformat()
        except ValueError:
            print('  Ngày chưa đúng. Hãy nhập theo ngày/tháng/năm, ví dụ 15/03/2025.')


def ask_money(prompt: str) -> int:
    """Ask for a non-negative whole-VND amount."""
    while True:
        value = input(prompt).strip().replace(',', '').replace('.', '').replace(' ', '')
        try:
            amount = int(value)
            if amount >= 0:
                return amount
        except ValueError:
            pass
        print('  Số tiền chưa đúng. Chỉ nhập số VND, ví dụ 15000000 (không nhập chữ VND).')
