"""Local account authentication using salted standard-library PBKDF2."""
import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime

ITERATIONS = 310_000


def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS)
    return digest.hex(), salt.hex()


def create_user(db: sqlite3.Connection, username: str, password: str, role: str, employee_id: int | None = None) -> int:
    username = username.strip()
    if not username or len(username) > 80:
        raise ValueError('Tên đăng nhập không hợp lệ.')
    if len(password) < 8:
        raise ValueError('Mật khẩu cần có ít nhất 8 ký tự.')
    if role not in ('admin', 'employee'):
        raise ValueError('Vai trò không hợp lệ.')
    if role == 'employee':
        if employee_id is None or not db.execute('SELECT 1 FROM employees WHERE id=?', (employee_id,)).fetchone():
            raise ValueError('Tài khoản nhân viên cần liên kết với nhân viên có thật.')
    else:
        employee_id = None
    digest, salt = _hash_password(password)
    cur = db.execute('INSERT INTO users(username,password_hash,password_salt,role,employee_id,created_at) VALUES(?,?,?,?,?,?)',
                     (username, digest, salt, role, employee_id, datetime.now().isoformat(timespec='seconds')))
    db.commit()
    return cur.lastrowid


def authenticate(db: sqlite3.Connection, username: str, password: str):
    row = db.execute('SELECT * FROM users WHERE username=?', (username.strip(),)).fetchone()
    if not row:
        # Perform a dummy hash to reduce username-enumeration timing differences.
        _hash_password(password, bytes(16))
        return None
    actual, _ = _hash_password(password, bytes.fromhex(row['password_salt']))
    if not hmac.compare_digest(actual, row['password_hash']):
        return None
    return row


def has_admin(db: sqlite3.Connection) -> bool:
    return db.execute("SELECT 1 FROM users WHERE role='admin' LIMIT 1").fetchone() is not None
