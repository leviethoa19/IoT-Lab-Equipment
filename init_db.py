import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
"""Tạo DB mới. Từ chối ghi đè DB có sẵn để tránh mất dữ liệu."""
from pathlib import Path
import sqlite3, argparse
from contextlib import closing
BASE=Path(__file__).resolve().parent
def initialize(path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb'):
        pass
    try:
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.executescript((BASE/'database/schema.sql').read_text(encoding='utf-8'))
            conn.executescript((BASE/'database/seed.sql').read_text(encoding='utf-8'))
    except Exception:
        path.unlink()
        raise
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--db',default=str(BASE/'database/lab_demo.sqlite3'))
    a=p.parse_args(); initialize(a.db); print('Đã tạo DB demo:',a.db)
