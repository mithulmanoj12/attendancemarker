import sqlite3
conn = sqlite3.connect('attendance.db')
cur = conn.cursor()
print('subjects with teacher IDs:')
for row in cur.execute('SELECT id, subject_code, subject_name, teacher_id FROM subjects ORDER BY id').fetchall():
    print(row)
print('\nstudent enrollments:')
for row in cur.execute('SELECT s.id, s.registration_number, s.name, ss.subject_id FROM students s LEFT JOIN student_subjects ss ON s.id = ss.student_id ORDER BY s.id').fetchall():
    print(row)
print('\nsubject enrollment counts:')
for row in cur.execute('SELECT subject_id, count(*) FROM student_subjects GROUP BY subject_id').fetchall():
    print(row)
print('\nlatest session subjects:')
for row in cur.execute('SELECT id, subject_id, slot_id, teacher_id, session_date, is_active FROM attendance_sessions ORDER BY id DESC LIMIT 10').fetchall():
    print(row)
conn.close()
