import sqlite3
from datetime import date

from company_management.database import connect
from company_management.services import Company
from company_management.cli.helpers import ask_date, ask_money

WIDTH = 68


def header(title: str) -> None:
    print(f"\n╔{'═' * (WIDTH - 2)}╗")
    print(f"║{title:^{WIDTH - 2}}║")
    print(f"╚{'═' * (WIDTH - 2)}╝")


def table(headers, rows) -> None:
    rows = [[str(value if value is not None else '-') for value in row] for row in rows]
    widths = [min(25, max(len(str(head)), *(len(row[i]) for row in rows)) if rows else len(str(head))) for i, head in enumerate(headers)]
    line = '+-' + '-+-'.join('-' * width for width in widths) + '-+'
    print(line)
    print('| ' + ' | '.join(str(value)[:width].ljust(width) for value, width in zip(headers, widths)) + ' |')
    print(line)
    for row in rows:
        print('| ' + ' | '.join(value[:width].ljust(width) for value, width in zip(row, widths)) + ' |')
    print(line)
    if not rows:
        print('  Chưa có dữ liệu.')


def employees_menu(app: Company) -> None:
    while True:
        header('QUẢN LÝ NHÂN VIÊN')
        print('  1. Danh sách / tìm kiếm\n  2. Thêm nhân viên\n  3. Xem chi tiết\n  4. Cập nhật thông tin\n  5. Xóa nhân viên\n  0. Quay lại')
        choice = input('  Chọn chức năng: ').strip()
        if choice == '0': return
        if choice == '1':
            query = input('  Từ khóa (Enter để xem tất cả): ').strip()
            records = app.employees(query)
            table(['ID', 'Mã', 'Họ tên', 'Phòng ban', 'Trạng thái', 'Lương VND'],
                  [[r['id'], r['code'], r['full_name'], r['department'] or '-', r['status'], f"{r['salary']:,}"] for r in records])
        elif choice == '2':
            name = input('  Họ tên (chữ, ví dụ: Nguyễn An): ').strip()
            phone = input('  Số điện thoại (chữ số, có thể bắt đầu bằng 0): ').strip()
            hire_date = ask_date('  Ngày vào làm (ngày/tháng/năm, ví dụ 15/03/2025): ')
            salary = ask_money('  Lương mỗi tháng (số tiền VND, chỉ nhập số, ví dụ 15000000): ')
            job_title = input('  Chức vụ (chữ, ví dụ: Kế toán): ').strip()
            departments = app.departments()
            if departments:
                table(['ID', 'Phòng ban'], [[d['id'], d['name']] for d in departments])
                department_id = input('  Phòng ban (nhập ID trong danh sách, hoặc Enter nếu chưa có): ').strip() or None
            else:
                print('  Chưa có phòng ban; có thể tạo phòng ban từ menu chính.')
                department_id = None
            employee_id = app.add_employee(f'NV-{__import__("uuid").uuid4().hex[:8].upper()}', name, hire_date, salary, int(department_id) if department_id else None, phone=phone, job_title=job_title)
            employee = app.employee(employee_id)
            department = next((d['name'] for d in departments if d['id'] == employee['department_id']), 'Chưa phân phòng ban')
            table(['Thông tin nhân viên mới', 'Giá trị'], [['ID tự tạo', employee['id']], ['Họ tên', employee['full_name']], ['Điện thoại', employee['phone']], ['Ngày vào làm', employee['hire_date']], ['Chức vụ', employee['job_title']], ['Lương/tháng (VND)', f"{employee['salary']:,}"], ['Phòng ban', department]])
        elif choice == '3':
            employee = app.employee(int(input('  ID nhân viên: ')))
            table(['Trường', 'Thông tin'], [[key, employee[key]] for key in employee.keys()])
        elif choice == '4':
            employee_id = int(input('  ID nhân viên: '))
            app.employee(employee_id)
            print('  Enter để giữ nguyên giá trị hiện tại.')
            changes = {}
            fields = [('full_name', 'Họ tên (chữ)'), ('phone', 'Số điện thoại (chữ số)'), ('hire_date', 'Ngày vào làm (ngày/tháng/năm)'), ('job_title', 'Chức vụ (chữ)'), ('salary', 'Lương tháng VND (chỉ nhập số)'), ('status', 'Trạng thái active/inactive'), ('department_id', 'Phòng ban (ID trong danh sách, 0 để bỏ)')]
            for key, prompt in fields:
                value = input(f'  {prompt}: ').strip()
                if value:
                    if key == 'department_id':
                        changes[key] = int(value) or None
                    elif key == 'hire_date':
                        changes[key] = __import__('datetime').datetime.strptime(value, '%d/%m/%Y').date().isoformat()
                    elif key == 'salary':
                        changes[key] = ask_money('  Lương tháng VND (chỉ nhập số, ví dụ 15000000): ')
                    else:
                        changes[key] = value
            if changes:
                app.update_employee(employee_id, **changes)
                print('✓ Đã cập nhật nhân viên.')
            else:
                print('Không có thay đổi.')
        elif choice == '5':
            employee_id = int(input('  ID nhân viên cần xóa: '))
            app.employee(employee_id)
            if input('  Xác nhận xóa? (y/N): ').strip().lower() == 'y':
                app.delete_employee(employee_id)
                print('✓ Đã xóa nhân viên.')
        else:
            print('Lựa chọn không hợp lệ.')
        input('\n  Nhấn Enter để tiếp tục...')


def main() -> None:
    import sys
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    if hasattr(sys.stdin, 'reconfigure'):
        sys.stdin.reconfigure(errors='replace')
    db = connect()
    app = Company(db)
    try:
        while True:
            header('HỆ THỐNG QUẢN LÝ CÔNG TY')
            print('  1. Quản lý nhân viên\n  2. Quản lý phòng ban\n  3. Chấm công\n  4. Nghỉ phép\n  5. Tiền lương\n  6. Dashboard\n  0. Thoát')
            try:
                choice = input('\n  Chọn chức năng: ').strip()
                if choice == '0':
                    print('\n  Tạm biệt!')
                    break
                if choice == '1':
                    employees_menu(app)
                elif choice == '2':
                    header('QUẢN LÝ PHÒNG BAN')
                    print('  1. Danh sách   2. Thêm   3. Xóa   0. Quay lại')
                    sub = input('  Chọn: ').strip()
                    if sub == '1':
                        records = app.departments()
                        table(['ID', 'Mã', 'Tên phòng ban', 'Số nhân viên'], [[r['id'], r['code'], r['name'], r['employee_count']] for r in records])
                    elif sub == '2':
                        department_id = app.add_department(input('  Mã phòng ban (chữ/số, ví dụ HCNS): '), input('  Tên phòng ban (chữ): '), input('  Mô tả (có thể bỏ trống): '))
                        department = next(d for d in app.departments() if d['id'] == department_id)
                        table(['Phòng ban vừa tạo', 'Giá trị'], [['ID tự tạo', department['id']], ['Mã', department['code']], ['Tên', department['name']]])
                    elif sub == '3':
                        app.delete_department(int(input('  ID: ')))
                        print('✓ Đã xóa phòng ban.')
                elif choice == '3':
                    header('CHẤM CÔNG')
                    print('  1. Check-in   2. Check-out   3. Xem hồ sơ   0. Quay lại')
                    sub = input('  Chọn: ').strip()
                    if sub == '1':
                        app.check_in(int(input('  Mã số nhân viên (xem trong danh sách nhân viên): '))); print('✓ Đã check-in.')
                    elif sub == '2':
                        app.check_out(int(input('  Mã số nhân viên (xem trong danh sách nhân viên): '))); print('✓ Đã check-out.')
                    elif sub == '3':
                        rows = db.execute('SELECT a.id,e.full_name,a.work_date,a.check_in,a.check_out,a.notes FROM attendance a JOIN employees e ON e.id=a.employee_id ORDER BY a.work_date DESC').fetchall()
                        table(['ID', 'Nhân viên', 'Ngày', 'Vào', 'Ra', 'Ghi chú'], [tuple(r) for r in rows])
                elif choice == '4':
                    header('QUẢN LÝ NGHỈ PHÉP')
                    print('  1. Gửi đơn   2. Danh sách   3. Duyệt   4. Từ chối   5. Hủy   0. Quay lại')
                    sub = input('  Chọn: ').strip()
                    if sub == '1':
                        app.submit_leave(int(input('  ID nhân viên: ')), input('  Loại annual/sick/unpaid/other: '), input('  Từ ngày: '), input('  Đến ngày: '), input('  Lý do: ')); print('✓ Đã gửi đơn.')
                    elif sub == '2':
                        rows = db.execute('SELECT id,employee_id,leave_type,start_date,end_date,status,reason FROM leaves ORDER BY id DESC').fetchall()
                        table(['ID', 'NV ID', 'Loại', 'Từ', 'Đến', 'Trạng thái', 'Lý do'], [tuple(r) for r in rows])
                    elif sub in ('3', '4'):
                        app.decide_leave(int(input('  ID đơn: ')), 'approved' if sub == '3' else 'rejected'); print('✓ Đã xử lý đơn.')
                    elif sub == '5':
                        app.cancel_leave(int(input('  ID đơn: '))); print('✓ Đã hủy đơn.')
                elif choice == '5':
                    header('QUẢN LÝ TIỀN LƯƠNG')
                    print('  1. Tạo bảng lương   2. Lịch sử   3. Tóm tắt tháng   0. Quay lại')
                    sub = input('  Chọn: ').strip()
                    if sub == '1':
                        app.generate_salary(int(input('  ID nhân viên: ')), input('  Tháng YYYY-MM: '), input('  Thưởng VND [0]: ') or 0, input('  Khấu trừ VND [0]: ') or 0); print('✓ Đã tạo bảng lương.')
                    elif sub == '2':
                        rows = db.execute('SELECT id,employee_id,payroll_month,base_salary,bonus,deduction,net_salary,payment_status FROM salaries ORDER BY payroll_month DESC').fetchall()
                        table(['ID', 'NV ID', 'Tháng', 'Lương gốc', 'Thưởng', 'Trừ', 'Thực nhận', 'TT'], [tuple(r) for r in rows])
                    elif sub == '3':
                        month = input('  Tháng YYYY-MM: ')
                        row = db.execute('SELECT count(*),coalesce(sum(base_salary),0),coalesce(sum(bonus),0),coalesce(sum(deduction),0),coalesce(sum(net_salary),0) FROM salaries WHERE payroll_month=?', (month,)).fetchone()
                        table(['Tháng', 'Số NV', 'Lương gốc', 'Thưởng', 'Khấu trừ', 'Thực nhận'], [[month, row[0], *[f'{v:,}' for v in row[1:]]]])
                elif choice == '6':
                    today = date.today().isoformat(); month = today[:7]
                    header('TỔNG QUAN CÔNG TY')
                    table(['Chỉ số', 'Giá trị'], [['Tổng nhân viên', db.execute('SELECT count(*) FROM employees').fetchone()[0]], ['Đang hoạt động', db.execute("SELECT count(*) FROM employees WHERE status='active'").fetchone()[0]], ['Ngừng hoạt động', db.execute("SELECT count(*) FROM employees WHERE status='inactive'").fetchone()[0]], ['Phòng ban', db.execute('SELECT count(*) FROM departments').fetchone()[0]], ['Có mặt hôm nay', db.execute('SELECT count(*) FROM attendance WHERE work_date=?', (today,)).fetchone()[0]], ['Đơn nghỉ chờ duyệt', db.execute("SELECT count(*) FROM leaves WHERE status='pending'").fetchone()[0]], ['Tổng lương tháng', f"{db.execute('SELECT coalesce(sum(net_salary),0) FROM salaries WHERE payroll_month=?', (month,)).fetchone()[0]:,} VND"]])
                else:
                    print('Lựa chọn không hợp lệ.')
            except (ValueError, sqlite3.Error, TypeError) as exc:
                print(f'\n  ✗ Không thực hiện được: {exc}')
            except (EOFError, KeyboardInterrupt):
                print('\n  Đã hủy thao tác.')
    finally:
        db.close()
