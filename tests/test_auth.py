import sqlite3
import tempfile
import unittest
from pathlib import Path

from company_management.auth import authenticate, create_user, has_admin
from company_management.database import connect
from company_management.services import Company


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = connect(Path(self.temp.name) / 'auth.db')
        self.company = Company(self.db)
        self.employee_id = self.company.add_employee('AUTH-1', 'Test User', '2025-01-01', 1000, phone='0123456789')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_admin_setup_and_login(self):
        self.assertFalse(has_admin(self.db))
        create_user(self.db, 'admin', 'strong-pass-1', 'admin')
        self.assertTrue(has_admin(self.db))
        self.assertEqual(authenticate(self.db, 'admin', 'strong-pass-1')['role'], 'admin')
        self.assertIsNone(authenticate(self.db, 'admin', 'wrong-pass'))

    def test_employee_account_link_and_login(self):
        create_user(self.db, 'staff', 'strong-pass-2', 'employee', self.employee_id)
        user = authenticate(self.db, 'staff', 'strong-pass-2')
        self.assertEqual(user['employee_id'], self.employee_id)
        self.assertEqual(user['role'], 'employee')

    def test_password_policy_and_employee_link(self):
        with self.assertRaises(ValueError):
            create_user(self.db, 'short', '123', 'admin')
        with self.assertRaises(ValueError):
            create_user(self.db, 'orphan', 'strong-pass-3', 'employee', 999)
        create_user(self.db, 'admin', 'strong-pass-4', 'admin')
        with self.assertRaises(sqlite3.IntegrityError):
            create_user(self.db, 'admin', 'strong-pass-5', 'admin')

    def test_password_not_stored_plaintext(self):
        create_user(self.db, 'admin', 'sensitive-pass', 'admin')
        row = self.db.execute('SELECT password_hash,password_salt FROM users').fetchone()
        self.assertNotIn('sensitive-pass', tuple(row))
        self.assertNotEqual(row['password_hash'], 'sensitive-pass')


if __name__ == '__main__':
    unittest.main()
