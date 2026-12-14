import sqlite3
import tempfile
import unittest
from pathlib import Path
from company_management.database import connect
from company_management.services import Company


class SystemTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=connect(Path(self.temp.name)/'test.db')
        self.app=Company(self.db)
        self.dept=self.app.add_department('ENG','Engineering')
        self.emp=self.app.add_employee('E001','An Nguyen','2024-01-01','10000000',self.dept)

    def tearDown(self): self.db.close(); self.temp.cleanup()

    def test_employee_crud_duplicate(self):
        self.assertEqual(len(self.app.employees()),1)
        with self.assertRaises(sqlite3.IntegrityError): self.app.add_employee('E001','Other','2024-01-01',100)
        self.app.update_employee(self.emp,full_name='An Tran')
        self.assertEqual(self.app.employee(self.emp)['full_name'],'An Tran')
        self.app.delete_employee(self.emp)

    def test_department_restriction_fk(self):
        with self.assertRaises(ValueError): self.app.delete_department(self.dept)
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute("INSERT INTO employees(code,full_name,hire_date,salary,status,created_at,updated_at,department_id) VALUES('x','x','2020-01-01',0,'active','x','x',999)")

    def test_attendance(self):
        day = '2025-01-01'
        self.app.check_in(self.emp, day)
        with self.assertRaisesRegex(ValueError, 'đã chấm công vào'):
            self.app.check_in(self.emp, day)
        with self.assertRaisesRegex(ValueError, 'chưa chấm công vào'):
            self.app.check_out(self.emp, '2025-01-02')
        self.app.check_out(self.emp, day)
        row = self.app.attendance_today(self.emp, day)
        self.assertIsNotNone(row['check_out'])
        with self.assertRaisesRegex(ValueError, 'đã chấm công ra'):
            self.app.check_out(self.emp, day)
        with self.assertRaisesRegex(ValueError, 'đã chấm công vào'):
            self.app.check_in(self.emp, day)

    def test_inactive_employee_cannot_check_in_or_out(self):
        day = '2025-01-02'
        self.app.check_in(self.emp, day)
        self.app.update_employee(self.emp, status='inactive')
        with self.assertRaisesRegex(ValueError, 'không hoạt động'):
            self.app.check_out(self.emp, day)
        with self.assertRaisesRegex(ValueError, 'không hoạt động'):
            self.app.check_in(self.emp, '2025-01-03')

    def test_leave(self):
        with self.assertRaises(ValueError): self.app.submit_leave(self.emp,'annual','2025-02-02','2025-02-01','bad')
        lid=self.app.submit_leave(self.emp,'annual','2025-02-01','2025-02-03','trip')
        with self.assertRaises(ValueError): self.app.submit_leave(self.emp,'sick','2025-02-03','2025-02-04','overlap')
        self.app.decide_leave(lid,'approved')
        with self.assertRaises(ValueError): self.app.decide_leave(lid,'rejected')

    def test_salary(self):
        sid=self.app.generate_salary(self.emp,'2025-01','1000','500')
        row=self.db.execute('SELECT * FROM salaries WHERE id=?',(sid,)).fetchone()
        self.assertEqual(row['net_salary'],10000500)
        with self.assertRaises(sqlite3.IntegrityError): self.app.generate_salary(self.emp,'2025-01')

if __name__=='__main__': unittest.main()
