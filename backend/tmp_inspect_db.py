import sqlite3

conn = sqlite3.connect('attendance.db')
cur = conn.cursor()
print('tables:', [row[0] for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()])
try:
    cnt = cur.execute('SELECT count(*) FROM student_subjects').fetchone()[0]
    print('student_subjects count:', cnt)
    print('student_subjects sample:', cur.execute('SELECT * FROM student_subjects LIMIT 10').fetchall())
except Exception as e:
    print('student_subjects error:', e)
try:
    print('attendance_sessions sample:', cur.execute('SELECT id,subject_id,slot_id,teacher_id,session_date,is_active FROM attendance_sessions ORDER BY id DESC LIMIT 5').fetchall())
except Exception as e:
    print('attendance_sessions error:', e)
conn.close()
