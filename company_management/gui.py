"""Desktop interface for the company management system using tkinter (stdlib)."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

from company_management.database import connect
from company_management.services import Company


class CompanyWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        super().title('Quản lý công ty')
        self.geometry('1100x700')
        self.minsize(900, 580)
        self.configure(bg='#f3f6fa')
        self.db = connect()
        self.company = Company(self.db)
        self._style()
        self._layout()
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.show_dashboard()

    def _style(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('Treeview', rowheight=30, font=('Segoe UI', 10), background='white', fieldbackground='white')
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'), background='#e7edf5')
        style.configure('TButton', font=('Segoe UI', 10), padding=(10, 7))

    def _layout(self):
        sidebar = tk.Frame(self, bg='#172b4d', width=220)
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text='COMPANY\nMANAGEMENT', fg='white', bg='#172b4d', font=('Segoe UI', 17, 'bold'), justify='left').pack(anchor='w', padx=22, pady=(28, 30))
        for label, handler in [('Tổng quan', self.show_dashboard), ('Nhân viên', self.show_employees), ('Phòng ban', self.show_departments), ('Chấm công', self.show_attendance), ('Nghỉ phép', self.show_leaves), ('Tiền lương', self.show_salaries)]:
            tk.Button(sidebar, text=label, command=handler, anchor='w', fg='#eaf0f8', bg='#172b4d', activebackground='#29466f', activeforeground='white', relief='flat', padx=22, pady=12, font=('Segoe UI', 11)).pack(fill='x')
        self.content = tk.Frame(self, bg='#f3f6fa')
        self.content.pack(side='left', fill='both', expand=True, padx=28, pady=24)

    def clear(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def page_title(self, text, subtitle=''):
        tk.Label(self.content, text=text, bg='#f3f6fa', fg='#172b4d', font=('Segoe UI', 22, 'bold')).pack(anchor='w')
        if subtitle:
            tk.Label(self.content, text=subtitle, bg='#f3f6fa', fg='#68778d', font=('Segoe UI', 10)).pack(anchor='w', pady=(3, 18))

    def table(self, columns, rows):
        frame = ttk.Frame(self.content)
        frame.pack(fill='both', expand=True, pady=12)
        tree = ttk.Treeview(frame, columns=columns, show='headings')
        yscroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
        xscroll = ttk.Scrollbar(frame, orient='horizontal', command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky='nsew'); yscroll.grid(row=0, column=1, sticky='ns'); xscroll.grid(row=1, column=0, sticky='ew')
        frame.rowconfigure(0, weight=1); frame.columnconfigure(0, weight=1)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=max(100, min(220, len(col) * 12)), anchor='w')
        for row in rows:
            tree.insert('', 'end', values=[('' if value is None else value) for value in row])
        return tree

    def buttonbar(self, *items):
        bar = ttk.Frame(self.content)
        bar.pack(fill='x', pady=8)
        for label, command in items:
            ttk.Button(bar, text=label, command=command).pack(side='left', padx=(0, 8))

    def prompt(self, title, fields):
        dialog = tk.Toplevel(self)
        dialog.title(title); dialog.transient(self); dialog.grab_set(); dialog.resizable(False, False)
        body = ttk.Frame(dialog, padding=20); body.pack(fill='both', expand=True)
        entries = {}
        for index, (key, label, default) in enumerate(fields):
            ttk.Label(body, text=label).grid(row=index, column=0, sticky='w', padx=(0, 14), pady=7)
            entry = ttk.Entry(body, width=38); entry.grid(row=index, column=1, pady=7)
            if default is not None: entry.insert(0, str(default))
            entries[key] = entry
        result = {'cancelled': True}
        def submit():
            result.clear()
            result.update({key: widget.get().strip() for key, widget in entries.items()})
            dialog.destroy()
        def cancel():
            dialog.destroy()
        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields), column=0, columnspan=2, sticky='e', pady=(12, 0))
        ttk.Button(buttons, text='Hủy', command=cancel).pack(side='left', padx=(0, 8))
        ttk.Button(buttons, text='Lưu', command=submit).pack(side='left')
        dialog.protocol('WM_DELETE_WINDOW', cancel)
        dialog.bind('<Return>', lambda _event: submit())
        self.wait_window(dialog)
        return None if result.get('cancelled') else result

    def selected_id(self, tree, label='ID'):
        selected = tree.selection()
        if not selected:
            messagebox.showinfo('Chọn mục', 'Hãy chọn một dòng trong danh sách trước.')
            return None
        return int(tree.item(selected[0], 'values')[0])

    def show_dashboard(self):
        self.clear(); self.page_title('Tổng quan', 'Tình hình hoạt động của công ty')
        today = date.today().isoformat(); month = today[:7]
        metrics = [('Tổng nhân viên', self.db.execute('SELECT count(*) FROM employees').fetchone()[0]), ('Đang hoạt động', self.db.execute("SELECT count(*) FROM employees WHERE status='active'").fetchone()[0]), ('Phòng ban', self.db.execute('SELECT count(*) FROM departments').fetchone()[0]), ('Có mặt hôm nay', self.db.execute('SELECT count(*) FROM attendance WHERE work_date=?', (today,)).fetchone()[0]), ('Đơn nghỉ chờ duyệt', self.db.execute("SELECT count(*) FROM leaves WHERE status='pending'").fetchone()[0]), ('Tổng lương tháng', f"{self.db.execute('SELECT coalesce(sum(net_salary),0) FROM salaries WHERE payroll_month=?', (month,)).fetchone()[0]:,} VND")]
        cards = tk.Frame(self.content, bg='#f3f6fa'); cards.pack(fill='x', pady=10)
        for index, (label, value) in enumerate(metrics):
            card = tk.Frame(cards, bg='white', padx=18, pady=16, highlightbackground='#e1e7ef', highlightthickness=1)
            card.grid(row=index // 3, column=index % 3, sticky='nsew', padx=6, pady=6)
            tk.Label(card, text=label, bg='white', fg='#68778d', font=('Segoe UI', 10)).pack(anchor='w')
            tk.Label(card, text=value, bg='white', fg='#172b4d', font=('Segoe UI', 19, 'bold')).pack(anchor='w', pady=(6, 0))
        for col in range(3): cards.columnconfigure(col, weight=1)
        self.page_title('Nhân sự theo phòng ban')
        self.table(['Phòng ban', 'Số nhân viên'], [(row['name'], row['employee_count']) for row in self.company.departments()])

    def show_employees(self):
        self.clear(); self.page_title('Nhân viên', 'Danh sách và thông tin chính')
        searchbar = ttk.Frame(self.content); searchbar.pack(fill='x')
        query = tk.StringVar(); ttk.Label(searchbar, text='Tìm theo tên, mã hoặc phòng ban:').pack(side='left')
        entry = ttk.Entry(searchbar, textvariable=query, width=34); entry.pack(side='left', padx=8)
        self.employee_tree = self.table(['ID', 'Mã', 'Họ tên', 'Điện thoại', 'Ngày vào làm', 'Chức vụ', 'Lương/tháng (VND)', 'Phòng ban', 'Trạng thái'], [])
        def refresh(*_):
            for item in self.employee_tree.get_children(): self.employee_tree.delete(item)
            for emp in self.company.employees(query.get()):
                self.employee_tree.insert('', 'end', values=[emp['id'], emp['code'], emp['full_name'], emp['phone'], emp['hire_date'], emp['job_title'], f"{emp['salary']:,}", emp['department'] or 'Chưa phân', emp['status']])
        ttk.Button(searchbar, text='Tìm', command=refresh).pack(side='left'); entry.bind('<Return>', refresh)
        refresh()
        self.buttonbar(('＋ Thêm nhân viên', self.add_employee), ('Sửa thông tin', self.edit_employee), ('Xóa nhân viên', self.delete_employee), ('Đổi trạng thái', self.toggle_employee))

    def add_employee(self):
        departments = self.company.departments()
        options = ', '.join(f"{d['id']}={d['name']}" for d in departments) or 'chưa có phòng ban'
        values = self.prompt('Thêm nhân viên', [('name', 'Họ tên (chữ)', ''), ('phone', 'Số điện thoại (chữ số)', ''), ('hire', 'Ngày vào làm (DD/MM/YYYY)', datetime.today().strftime('%d/%m/%Y')), ('title', 'Chức vụ (chữ)', ''), ('salary', 'Lương/tháng VND (chỉ nhập số)', ''), ('dept', f'Phòng ban (nhập ID: {options})', '')])
        if not values: return
        try:
            if not values['name'] or not values['phone'] or not values['title'] or not values['salary']:
                raise ValueError('Hãy điền họ tên, số điện thoại, chức vụ và mức lương.')
            hire = datetime.strptime(values['hire'], '%d/%m/%Y').date().isoformat()
            salary = int(values['salary'].replace(',', '').replace('.', '').replace(' ', ''))
            dept_id = int(values['dept']) if values['dept'] else None
            if dept_id is not None and dept_id not in {d['id'] for d in departments}:
                raise ValueError('ID phòng ban không có trong danh sách.')
            employee_id = self.company.add_employee(f"NV-{__import__('uuid').uuid4().hex[:8].upper()}", values['name'], hire, salary, dept_id, phone=values['phone'], job_title=values['title'])
            emp = self.company.employee(employee_id)
            messagebox.showinfo('Đã tạo nhân viên', f"Đã lưu thành công. ID tự tạo: {employee_id}\nTên: {emp['full_name']}\nĐiện thoại: {emp['phone']}\nNgày vào làm: {emp['hire_date']}\nChức vụ: {emp['job_title']}\nLương: {emp['salary']:,} VND")
            self.show_employees()
        except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể lưu', str(exc))

    def edit_employee(self):
        employee_id = self.selected_id(self.employee_tree)
        if employee_id is None: return
        emp = self.company.employee(employee_id)
        values = self.prompt('Sửa nhân viên', [('name', 'Họ tên (Enter giữ nguyên)', emp['full_name']), ('phone', 'Số điện thoại', emp['phone']), ('hire', 'Ngày vào làm (DD/MM/YYYY)', datetime.strptime(emp['hire_date'], '%Y-%m-%d').strftime('%d/%m/%Y')), ('title', 'Chức vụ', emp['job_title']), ('salary', 'Lương/tháng VND (chỉ nhập số)', emp['salary'])])
        if values:
            try:
                if not values['name'] or not values['phone'] or not values['title'] or not values['salary']:
                    raise ValueError('Họ tên, số điện thoại, chức vụ và mức lương không được để trống.')
                salary = int(values['salary'].replace(',', '').replace('.', '').replace(' ', ''))
                self.company.update_employee(employee_id, full_name=values['name'], phone=values['phone'], hire_date=datetime.strptime(values['hire'], '%d/%m/%Y').date().isoformat(), job_title=values['title'], salary=salary)
                self.show_employees()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể cập nhật', str(exc))

    def delete_employee(self):
        employee_id = self.selected_id(self.employee_tree)
        if employee_id is not None and messagebox.askyesno('Xác nhận xóa', 'Xóa nhân viên đã chọn? Hồ sơ liên quan có thể khiến thao tác bị từ chối.'):
            try: self.company.delete_employee(employee_id); self.show_employees()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể xóa', str(exc))

    def toggle_employee(self):
        employee_id = self.selected_id(self.employee_tree)
        if employee_id is not None:
            emp = self.company.employee(employee_id)
            self.company.update_employee(employee_id, status='inactive' if emp['status'] == 'active' else 'active')
            self.show_employees()

    def show_departments(self):
        self.clear(); self.page_title('Phòng ban')
        self.dept_tree = self.table(['ID', 'Mã', 'Tên phòng ban', 'Mô tả', 'Số nhân viên'], [[d['id'], d['code'], d['name'], d['description'], d['employee_count']] for d in self.company.departments()])
        self.buttonbar(('＋ Thêm phòng ban', self.add_department), ('Xóa phòng ban', self.delete_department))

    def add_department(self):
        values = self.prompt('Thêm phòng ban', [('code', 'Mã (chữ/số)', ''), ('name', 'Tên phòng ban (chữ)', ''), ('description', 'Mô tả (có thể bỏ trống)', '')])
        if values:
            try:
                if not values['code'] or not values['name']:
                    raise ValueError('Mã và tên phòng ban không được để trống.')
                ident = self.company.add_department(values['code'], values['name'], values['description'])
                messagebox.showinfo('Đã tạo phòng ban', f"Đã lưu phòng ban '{values['name']}'. ID tự tạo: {ident}")
                self.show_departments()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể lưu', str(exc))

    def delete_department(self):
        ident = self.selected_id(self.dept_tree)
        if ident and messagebox.askyesno('Xác nhận xóa', 'Xóa phòng ban đã chọn?'):
            try: self.company.delete_department(ident); self.show_departments()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể xóa', str(exc))

    def show_attendance(self):
        self.clear(); self.page_title('Chấm công')
        self.table(['ID', 'Nhân viên', 'Ngày', 'Giờ vào', 'Giờ ra', 'Ghi chú'], [tuple(r) for r in self.db.execute('SELECT a.id,e.full_name,a.work_date,a.check_in,a.check_out,a.notes FROM attendance a JOIN employees e ON e.id=a.employee_id ORDER BY a.work_date DESC')])
        self.buttonbar(('Check-in', self.check_in), ('Check-out', self.check_out))

    def employee_choices(self):
        return self.company.employees()

    def choose_employee(self, prompt):
        employees = self.employee_choices()
        if not employees: messagebox.showinfo('Không có nhân viên', 'Hãy tạo nhân viên trước.'); return None
        choices = '\n'.join(f"{emp['id']} — {emp['full_name']} ({emp['code']})" for emp in employees)
        values = self.prompt(prompt, [('id', f'Nhập ID nhân viên:\n{choices}', '')])
        if not values: return None
        if not values['id']:
            raise ValueError('Hãy nhập ID nhân viên trong danh sách.')
        ident = int(values['id'])
        if ident not in {emp['id'] for emp in employees}:
            raise ValueError('ID nhân viên không có trong danh sách.')
        self.company.employee(ident)
        return ident

    def check_in(self):
        try:
            ident = self.choose_employee('Check-in')
            if ident: self.company.check_in(ident); self.show_attendance()
        except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể check-in', str(exc))

    def check_out(self):
        try:
            ident = self.choose_employee('Check-out')
            if ident: self.company.check_out(ident); self.show_attendance()
        except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể check-out', str(exc))

    def show_leaves(self):
        self.clear(); self.page_title('Nghỉ phép')
        self.leave_tree = self.table(['ID', 'Nhân viên', 'Loại', 'Từ ngày', 'Đến ngày', 'Lý do', 'Trạng thái'], [tuple(r) for r in self.db.execute('SELECT l.id,e.full_name,l.leave_type,l.start_date,l.end_date,l.reason,l.status FROM leaves l JOIN employees e ON e.id=l.employee_id ORDER BY l.id DESC')])
        self.buttonbar(('＋ Tạo đơn', self.add_leave), ('Duyệt', lambda: self.decide_leave('approved')), ('Từ chối', lambda: self.decide_leave('rejected')), ('Hủy đơn chờ', self.cancel_leave))

    def add_leave(self):
        employees = self.company.employees()
        choices = ', '.join(f"{emp['id']}={emp['full_name']}" for emp in employees) or 'chưa có nhân viên'
        values = self.prompt('Tạo đơn nghỉ', [('employee', f'Nhân viên (chọn ID: {choices})', ''), ('type', 'Loại (annual/sick/unpaid/other)', 'annual'), ('start', 'Ngày bắt đầu (YYYY-MM-DD)', ''), ('end', 'Ngày kết thúc (YYYY-MM-DD)', ''), ('reason', 'Lý do', '')])
        if values:
            try:
                if not employees:
                    raise ValueError('Hãy tạo nhân viên trước khi gửi đơn nghỉ.')
                if not all(values[key] for key in ('employee', 'type', 'start', 'end', 'reason')):
                    raise ValueError('Vui lòng điền đầy đủ các trường.')
                if int(values['employee']) not in {emp['id'] for emp in employees}:
                    raise ValueError('ID nhân viên không có trong danh sách.')
                ident = self.company.submit_leave(int(values['employee']), values['type'], values['start'], values['end'], values['reason'])
                messagebox.showinfo('Đã tạo đơn', f'Đơn nghỉ đã lưu. ID tự tạo: {ident}')
                self.show_leaves()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể lưu', str(exc))

    def decide_leave(self, status):
        ident = self.selected_id(self.leave_tree)
        if ident is not None:
            try: self.company.decide_leave(ident, status); self.show_leaves()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể xử lý', str(exc))

    def cancel_leave(self):
        ident = self.selected_id(self.leave_tree)
        if ident is not None:
            try: self.company.cancel_leave(ident); self.show_leaves()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể hủy', str(exc))

    def show_salaries(self):
        self.clear(); self.page_title('Tiền lương')
        self.table(['ID', 'Nhân viên', 'Tháng', 'Lương gốc', 'Thưởng', 'Khấu trừ', 'Thực nhận', 'Trạng thái'], [tuple(r) for r in self.db.execute('SELECT s.id,e.full_name,s.payroll_month,s.base_salary,s.bonus,s.deduction,s.net_salary,s.payment_status FROM salaries s JOIN employees e ON e.id=s.employee_id ORDER BY s.payroll_month DESC')])
        self.buttonbar(('＋ Tạo bảng lương', self.add_salary))

    def add_salary(self):
        employees = self.company.employees()
        choices = ', '.join(f"{emp['id']}={emp['full_name']}" for emp in employees) or 'chưa có nhân viên'
        values = self.prompt('Tạo bảng lương', [('employee', f'Nhân viên (chọn ID: {choices})', ''), ('month', 'Tháng lương (YYYY-MM)', date.today().strftime('%Y-%m')), ('bonus', 'Thưởng VND (chỉ nhập số)', '0'), ('deduction', 'Khấu trừ VND (chỉ nhập số)', '0')])
        if values:
            try:
                if not employees:
                    raise ValueError('Hãy tạo nhân viên trước khi lập lương.')
                if not values['employee']:
                    raise ValueError('Hãy nhập ID nhân viên trong danh sách.')
                if int(values['employee']) not in {emp['id'] for emp in employees}:
                    raise ValueError('ID nhân viên không có trong danh sách.')
                ident = self.company.generate_salary(int(values['employee']), values['month'], values['bonus'] or 0, values['deduction'] or 0)
                messagebox.showinfo('Đã tạo bảng lương', f'Bản ghi lương đã lưu. ID tự tạo: {ident}')
                self.show_salaries()
            except (ValueError, sqlite3.Error) as exc: messagebox.showerror('Không thể lưu', str(exc))

    def close(self):
        self.db.close()
        self.destroy()


def main():
    CompanyWindow().mainloop()
