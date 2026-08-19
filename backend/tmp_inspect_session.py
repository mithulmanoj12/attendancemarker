import sqlite3
conn = sqlite3.connect('attendance.db')
cur = conn.cursor()
print('subjects:')
for row in cur.execute('SELECT id, subject_code, subject_name FROM subjects ORDER BY id').fetchall():
    print(row)
print('\nstudents:')
for row in cur.execute('SELECT id, registration_number, name FROM students ORDER BY id').fetchall():
    print(row)
print('\nstudent_subjects:')
for row in cur.execute('SELECT student_id, subject_id FROM student_subjects').fetchall():
    print(row)
print('\nattendance_sessions:')
for row in cur.execute('SELECT id, subject_id, slot_id, teacher_id, session_date, is_active FROM attendance_sessions ORDER BY id DESC LIMIT 10').fetchall():
    print(row)
conn.close()
