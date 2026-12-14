from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import sqlite3


def now():
    return datetime.now().isoformat(timespec="seconds")


def money(value) -> int:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Số tiền không hợp lệ") from exc
    if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
        raise ValueError("Số tiền phải là số VND nguyên không âm")
    return int(amount)


class Company:
    def __init__(self, db: sqlite3.Connection):
        self.db = db

    def add_department(self, code, name, description=''):
        if not code.strip() or not name.strip(): raise ValueError("Mã và tên phòng ban không được trống")
        cur = self.db.execute("INSERT INTO departments(code,name,description,created_at) VALUES(?,?,?,?)", (code.strip(),name.strip(),description,now()))
        self.db.commit(); return cur.lastrowid

    def add_employee(self, code, name, hire_date, salary, department_id=None, **fields):
        if not code.strip() or not name.strip(): raise ValueError("Mã và họ tên không được trống")
        date.fromisoformat(hire_date)
        amount = money(salary)
        status = fields.pop('status','active')
        if status not in ('active','inactive'): raise ValueError("Trạng thái không hợp lệ")
        stamp=now()
        cur=self.db.execute("INSERT INTO employees(code,full_name,hire_date,salary,department_id,gender,birth_date,phone,email,address,job_title,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(code.strip(),name.strip(),hire_date,amount,department_id,fields.get('gender',''),fields.get('birth_date',''),fields.get('phone',''),fields.get('email',''),fields.get('address',''),fields.get('job_title',''),status,stamp,stamp))
        self.db.commit(); return cur.lastrowid

    def employees(self, query=''):
        q=f"%{query}%"
        return self.db.execute("SELECT e.*,d.name department FROM employees e LEFT JOIN departments d ON d.id=e.department_id WHERE e.full_name LIKE ? OR e.code LIKE ? OR d.name LIKE ? ORDER BY e.id",(q,q,q)).fetchall()

    def employee(self, employee_id):
        row=self.db.execute("SELECT * FROM employees WHERE id=?",(employee_id,)).fetchone()
        if not row: raise ValueError("Không tìm thấy nhân viên")
        return row

    def update_employee(self, employee_id, **changes):
        allowed={'full_name','gender','birth_date','phone','email','address','department_id','job_title','hire_date','salary','status'}
        if not changes or changes.keys()-allowed: raise ValueError("Thông tin cập nhật không hợp lệ")
        if 'full_name' in changes and not str(changes['full_name']).strip(): raise ValueError("Họ tên không được để trống")
        if 'salary' in changes: changes['salary']=money(changes['salary'])
        if 'status' in changes and changes['status'] not in ('active','inactive'): raise ValueError("Trạng thái không hợp lệ")
        if 'hire_date' in changes: date.fromisoformat(changes['hire_date'])
        if 'birth_date' in changes and changes['birth_date']: date.fromisoformat(changes['birth_date'])
        if 'department_id' in changes and changes['department_id'] is not None:
            if not self.db.execute("SELECT 1 FROM departments WHERE id=?", (changes['department_id'],)).fetchone():
                raise ValueError("Không tìm thấy phòng ban")
        changes['updated_at']=now()
        sql=', '.join(f"{key}=?" for key in changes)
        cur=self.db.execute(f"UPDATE employees SET {sql} WHERE id=?",(*changes.values(),employee_id)); self.db.commit()
        if not cur.rowcount: raise ValueError("Không tìm thấy nhân viên")

    def delete_employee(self, employee_id):
        cur=self.db.execute("DELETE FROM employees WHERE id=?",(employee_id,)); self.db.commit()
        if not cur.rowcount: raise ValueError("Không tìm thấy nhân viên")

    def departments(self):
        return self.db.execute("SELECT d.*,count(e.id) employee_count FROM departments d LEFT JOIN employees e ON e.department_id=d.id GROUP BY d.id ORDER BY d.id").fetchall()

    def delete_department(self, department_id):
        cur=self.db.execute("DELETE FROM departments WHERE id=? AND NOT EXISTS(SELECT 1 FROM employees WHERE department_id=?)",(department_id,department_id)); self.db.commit()
        if not cur.rowcount: raise ValueError("Không tồn tại hoặc phòng ban còn nhân viên")

    def attendance_today(self, employee_id, work_date=None):
        """Return the employee's attendance record for the date, if present."""
        day = work_date or date.today().isoformat()
        date.fromisoformat(day)
        return self.db.execute(
            "SELECT * FROM attendance WHERE employee_id=? AND work_date=?",
            (employee_id, day),
        ).fetchone()

    def check_in(self, employee_id, work_date=None):
        emp = self.employee(employee_id)
        if emp['status'] != 'active':
            raise ValueError("Nhân viên không hoạt động")
        day = work_date or date.today().isoformat()
        date.fromisoformat(day)
        if self.attendance_today(employee_id, day):
            raise ValueError("Bạn đã chấm công vào trong ngày hôm nay.")
        check_in = datetime.now().strftime('%H:%M:%S.%f')
        try:
            cur = self.db.execute(
                "INSERT INTO attendance(employee_id,work_date,check_in) VALUES(?,?,?)",
                (employee_id, day, check_in),
            )
            self.db.commit()
        except sqlite3.IntegrityError:
            self.db.rollback()
            raise ValueError("Bạn đã chấm công vào trong ngày hôm nay.") from None
        return cur.lastrowid

    def check_out(self, employee_id, work_date=None):
        emp = self.employee(employee_id)
        if emp['status'] != 'active':
            raise ValueError("Nhân viên không hoạt động")
        day = work_date or date.today().isoformat()
        date.fromisoformat(day)
        row = self.attendance_today(employee_id, day)
        if not row:
            raise ValueError("Bạn chưa chấm công vào hôm nay.")
        if row['check_out'] is not None:
            raise ValueError("Bạn đã chấm công ra trong ngày hôm nay.")
        checked_in = datetime.strptime(row['check_in'], '%H:%M:%S.%f') if '.' in row['check_in'] else datetime.strptime(row['check_in'], '%H:%M:%S')
        checked_out = datetime.now()
        if checked_out.time() <= checked_in.time():
            raise ValueError("Giờ chấm công ra phải sau giờ chấm công vào.")
        out = checked_out.strftime('%H:%M:%S.%f')
        cur = self.db.execute(
            "UPDATE attendance SET check_out=? WHERE id=? AND check_out IS NULL",
            (out, row['id']),
        )
        if not cur.rowcount:
            self.db.rollback()
            raise ValueError("Bạn đã chấm công ra trong ngày hôm nay.")
        self.db.commit()

    def submit_leave(self, employee_id, leave_type, start, end, reason):
        date.fromisoformat(start); date.fromisoformat(end)
        if end < start: raise ValueError("Ngày kết thúc trước ngày bắt đầu")
        if leave_type not in ('annual','sick','unpaid','other'): raise ValueError("Loại nghỉ không hợp lệ")
        overlap=self.db.execute("SELECT 1 FROM leaves WHERE employee_id=? AND status IN ('pending','approved') AND start_date<=? AND end_date>=?",(employee_id,end,start)).fetchone()
        if overlap: raise ValueError("Trùng với đơn nghỉ đang chờ hoặc đã duyệt")
        cur=self.db.execute("INSERT INTO leaves(employee_id,leave_type,start_date,end_date,reason,status,created_at) VALUES(?,?,?,?,?,'pending',?)",(employee_id,leave_type,start,end,reason,now())); self.db.commit(); return cur.lastrowid

    def decide_leave(self, leave_id, status):
        if status not in ('approved','rejected'): raise ValueError("Quyết định không hợp lệ")
        cur=self.db.execute("UPDATE leaves SET status=? WHERE id=? AND status='pending'",(status,leave_id)); self.db.commit()
        if not cur.rowcount: raise ValueError("Chỉ đơn chờ mới được xử lý")

    def cancel_leave(self, leave_id):
        cur=self.db.execute("UPDATE leaves SET status='cancelled' WHERE id=? AND status='pending'",(leave_id,)); self.db.commit()
        if not cur.rowcount: raise ValueError("Chỉ đơn chờ mới được hủy")

    def generate_salary(self, employee_id, month, bonus=0, deduction=0):
        if len(month)!=7 or month[4]!='-': raise ValueError("Tháng phải theo YYYY-MM")
        base=self.employee(employee_id)['salary']; bonus=money(bonus); deduction=money(deduction)
        if deduction > base+bonus: raise ValueError("Khấu trừ vượt tổng thu nhập")
        cur=self.db.execute("INSERT INTO salaries(employee_id,payroll_month,base_salary,bonus,deduction,net_salary,payment_status,created_at) VALUES(?,?,?,?,?,?,'unpaid',?)",(employee_id,month,base,bonus,deduction,base+bonus-deduction,now())); self.db.commit(); return cur.lastrowid
