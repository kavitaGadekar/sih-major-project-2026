import sqlite3

# database create / connect
conn = sqlite3.connect("dbt.db")
cur = conn.cursor()

# students table (Updated SIH Level Structure)
cur.execute("""
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    aadhaar TEXT UNIQUE NOT NULL,
    bank_name TEXT NOT NULL,
    account_no TEXT NOT NULL,
    mobile TEXT NOT NULL,
    password TEXT NOT NULL,
    dbt_status TEXT DEFAULT 'Pending'
)
""")

conn.commit()
conn.close()

print("Database & table created successfully with updated structure!")