from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "company.db"
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS departments (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS employees (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, full_name TEXT NOT NULL,
 gender TEXT NOT NULL DEFAULT '', birth_date TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
 email TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '', department_id INTEGER REFERENCES departments(id) ON DELETE RESTRICT,
 job_title TEXT NOT NULL DEFAULT '', hire_date TEXT NOT NULL, salary INTEGER NOT NULL CHECK(salary>=0),
 status TEXT NOT NULL CHECK(status IN ('active','inactive')), created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance (
 id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE RESTRICT,
 work_date TEXT NOT NULL, check_in TEXT NOT NULL, check_out TEXT, notes TEXT NOT NULL DEFAULT '', UNIQUE(employee_id,work_date)
);
CREATE TABLE IF NOT EXISTS leaves (
 id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE RESTRICT,
 leave_type TEXT NOT NULL CHECK(leave_type IN ('annual','sick','unpaid','other')), start_date TEXT NOT NULL,
 end_date TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected','cancelled')), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS salaries (
 id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL REFERENCES employees(id) ON DELETE RESTRICT,
 payroll_month TEXT NOT NULL, base_salary INTEGER NOT NULL CHECK(base_salary>=0), bonus INTEGER NOT NULL CHECK(bonus>=0),
 deduction INTEGER NOT NULL CHECK(deduction>=0), net_salary INTEGER NOT NULL CHECK(net_salary>=0),
 payment_status TEXT NOT NULL CHECK(payment_status IN ('unpaid','paid')), created_at TEXT NOT NULL, UNIQUE(employee_id,payroll_month)
);
CREATE INDEX IF NOT EXISTS idx_employee_name ON employees(full_name);
CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(work_date);
CREATE INDEX IF NOT EXISTS idx_leave_status ON leaves(status);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 password_salt TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','employee')),
 employee_id INTEGER UNIQUE REFERENCES employees(id) ON DELETE CASCADE,
 created_at TEXT NOT NULL,
 CHECK((role='admin' AND employee_id IS NULL) OR (role='employee' AND employee_id IS NOT NULL))
);
"""


def connect(path: str | Path = DEFAULT_DB) -> sqlite3.Connection:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(target)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db
