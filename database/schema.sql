PRAGMA foreign_keys=ON;
CREATE TABLE students (
 id INTEGER PRIMARY KEY, student_code TEXT NOT NULL UNIQUE,
 full_name TEXT NOT NULL, class_name TEXT NOT NULL DEFAULT '',
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))
);
CREATE TABLE devices (
 id INTEGER PRIMARY KEY, device_code TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL, maintenance INTEGER NOT NULL DEFAULT 0 CHECK(maintenance IN (0,1))
);
CREATE TABLE rfid_tags (
 uid TEXT PRIMARY KEY CHECK(length(uid)>0 AND uid=upper(uid) AND uid NOT GLOB '*[^0-9A-F]*'),
 student_id INTEGER UNIQUE REFERENCES students(id),
 device_id INTEGER UNIQUE REFERENCES devices(id),
 CHECK((student_id IS NOT NULL)+(device_id IS NOT NULL)=1)
);
CREATE TABLE face_profiles (
 student_id INTEGER PRIMARY KEY REFERENCES students(id),
 model_name TEXT NOT NULL, model_version TEXT NOT NULL,
 embedding_path TEXT NOT NULL, consent_at TEXT NOT NULL, registered_at TEXT NOT NULL
);
CREATE TABLE requests (
 request_id TEXT PRIMARY KEY, station_id TEXT NOT NULL,
 payload_json TEXT NOT NULL, response_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE loans (
 id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id),
 device_id INTEGER NOT NULL REFERENCES devices(id),
 borrowed_at TEXT NOT NULL, due_at TEXT NOT NULL, returned_at TEXT,
 borrow_request_id TEXT NOT NULL UNIQUE REFERENCES requests(request_id),
 return_request_id TEXT UNIQUE REFERENCES requests(request_id),
 verification_mode TEXT NOT NULL CHECK(verification_mode IN ('SIMULATED','FACE_1_TO_1')),
 CHECK(due_at>=borrowed_at), CHECK(returned_at IS NULL OR returned_at>=borrowed_at),
 CHECK((returned_at IS NULL)=(return_request_id IS NULL))
);
CREATE UNIQUE INDEX one_open_loan_per_device ON loans(device_id) WHERE returned_at IS NULL;
CREATE TABLE event_logs (
 id INTEGER PRIMARY KEY, request_id TEXT REFERENCES requests(request_id),
 event_type TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE VIEW device_status AS
 SELECT d.*, CASE WHEN l.id IS NOT NULL THEN 'BORROWED'
 WHEN d.maintenance=1 THEN 'MAINTENANCE' ELSE 'AVAILABLE' END AS status,
 l.id AS loan_id, l.student_id, l.due_at
 FROM devices d LEFT JOIN loans l ON l.device_id=d.id AND l.returned_at IS NULL;
CREATE VIEW overdue_loans AS SELECT * FROM loans
 WHERE returned_at IS NULL AND julianday(due_at)<julianday('now');
