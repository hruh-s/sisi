import sqlite3

def init_db():
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS work (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            hours REAL,
            rate REAL,
            salary REAL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY,
            rate REAL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            amount REAL,
            description TEXT,
            category TEXT
        )
    """)

    conn.commit()
    conn.close()


def set_rate(rate):
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM settings")
    cur.execute("INSERT INTO settings (id, rate) VALUES (1, ?)", (rate,))
    conn.commit()
    conn.close()


def get_rate():
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("SELECT rate FROM settings WHERE id=1")
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def add_record(date, hours, rate):
    salary = hours * rate
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO work (date, hours, rate, salary) VALUES (?, ?, ?, ?)",
                (date, hours, rate, salary))
    conn.commit()
    conn.close()
    return salary


def get_today(date):
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("SELECT hours, rate, salary FROM work WHERE date=?", (date,))
    row = cur.fetchone()
    conn.close()
    return row


def get_month(month):
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("SELECT SUM(hours), SUM(salary) FROM work WHERE date LIKE ?", (f"{month}%",))
    row = cur.fetchone()
    conn.close()
    return row


def get_all():
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("SELECT SUM(hours), SUM(salary) FROM work")
    row = cur.fetchone()
    conn.close()
    return row


def add_expense(date, amount, description, category):
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO expenses (date, amount, description, category) VALUES (?, ?, ?, ?)",
        (date, amount, description, category)
    )
    conn.commit()
    conn.close()


def get_all_expenses():
    conn = sqlite3.connect("work.db")
    cur = conn.cursor()
    cur.execute("SELECT date, amount, description, category FROM expenses ORDER BY date ASC")
    rows = cur.fetchall()
    conn.close()
    return rows
