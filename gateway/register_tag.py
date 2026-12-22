import argparse,sqlite3,re
from pathlib import Path
from contextlib import closing
from .protocol import UID
p=argparse.ArgumentParser(description='Replace a demo RFID UID after reading a real card. No loan transaction.')
p.add_argument('--student-code');p.add_argument('--device-code');p.add_argument('--uid',required=True)
p.add_argument('--db',default=str(Path(__file__).resolve().parents[1]/'database/lab_demo.sqlite3'))
a=p.parse_args()
if bool(a.student_code)==bool(a.device_code):p.error('Choose exactly one of --student-code or --device-code')
uid=a.uid.upper().replace(':','').replace(' ','')
if not UID.fullmatch(uid):p.error('UID must have 4, 7 or 10 bytes in hexadecimal')
table,column,key,code=('students','student_id','student_code',a.student_code) if a.student_code else ('devices','device_id','device_code',a.device_code)
if not Path(a.db).exists():raise SystemExit('Database not found; run python init_db.py')
with closing(sqlite3.connect(Path(a.db).resolve().as_uri()+'?mode=rw',uri=True)) as c,c:
 c.execute('PRAGMA foreign_keys=ON')
 row=c.execute(f'SELECT id FROM {table} WHERE {key}=?',(code,)).fetchone()
 if not row:raise SystemExit('Student/device code not found')
 try:
  c.execute(f'DELETE FROM rfid_tags WHERE {column}=?',(row[0],))
  c.execute(f'INSERT INTO rfid_tags(uid,{column}) VALUES(?,?)',(uid,row[0]))
 except sqlite3.IntegrityError:raise SystemExit('UID already used or violates data constraints. Original UID is preserved.')
print('UID registered:',code,uid)
