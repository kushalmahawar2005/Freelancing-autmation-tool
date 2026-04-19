import sqlite3
from datetime import datetime

DB_FILE = "leads.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            category TEXT,
            phone TEXT,
            status TEXT DEFAULT 'pending',
            dm_sent INTEGER DEFAULT 0,
            whatsapp_sent INTEGER DEFAULT 0,
            followup_sent INTEGER DEFAULT 0,
            replied INTEGER DEFAULT 0,
            notes TEXT,
            created_at TEXT,
            last_action TEXT
        )
    """)
    # Existing DB ke liye naye columns add karo
    for col in ["phone TEXT", "whatsapp_sent INTEGER DEFAULT 0"]:
        try:
            c.execute(f"ALTER TABLE leads ADD COLUMN {col}")
        except Exception:
            pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS checked_places (
            place_key TEXT PRIMARY KEY,
            name TEXT,
            query TEXT,
            has_website INTEGER DEFAULT 0,
            phone TEXT,
            checked_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def normalize_place_key(place_url):
    return (place_url or "").split("?")[0].strip()


def is_place_checked(place_url):
    place_key = normalize_place_key(place_url)
    if not place_key:
        return False

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT 1 FROM checked_places WHERE place_key=? LIMIT 1", (place_key,))
    exists = c.fetchone() is not None
    conn.close()
    return exists


def mark_place_checked(place_url, name="", query="", has_website=0, phone=""):
    place_key = normalize_place_key(place_url)
    if not place_key:
        return

    normalized_phone = (phone or "").strip()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        """
        INSERT OR IGNORE INTO checked_places
        (place_key, name, query, has_website, phone, checked_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (place_key, name, query, int(bool(has_website)), normalized_phone, now)
    )
    c.execute(
        """
        UPDATE checked_places
        SET name=?, query=?, has_website=?,
            phone=CASE WHEN ? != '' THEN ? ELSE phone END,
            checked_at=?
        WHERE place_key=?
        """,
        (name, query, int(bool(has_website)), normalized_phone, normalized_phone, now, place_key)
    )
    conn.commit()
    conn.close()


def add_lead(username, category):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    inserted = False
    try:
        c.execute("""
            INSERT OR IGNORE INTO leads (username, category, created_at)
            VALUES (?, ?, ?)
        """, (username, category, datetime.now().strftime("%Y-%m-%d %H:%M")))
        inserted = c.rowcount > 0
        conn.commit()
    except:
        pass
    finally:
        conn.close()
    return inserted


def update_lead_phone(username, phone):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE leads SET phone=? WHERE username=?", (phone, username))
    conn.commit()
    conn.close()


def mark_whatsapp_sent(username):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        UPDATE leads SET whatsapp_sent=1, dm_sent=1, status='contacted',
        last_action=? WHERE username=?
    """, (datetime.now().strftime("%Y-%m-%d %H:%M"), username))
    conn.commit()
    conn.close()


def mark_dm_sent(username):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        UPDATE leads SET dm_sent=1, status='contacted',
        last_action=? WHERE username=?
    """, (datetime.now().strftime("%Y-%m-%d %H:%M"), username))
    conn.commit()
    conn.close()


def mark_replied(username):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        UPDATE leads SET replied=1, status='replied',
        last_action=? WHERE username=?
    """, (datetime.now().strftime("%Y-%m-%d %H:%M"), username))
    conn.commit()
    conn.close()


def get_pending_leads():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT username, category, phone FROM leads WHERE dm_sent=0")
    leads = c.fetchall()
    conn.close()
    return leads


def get_stats():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    stats = {}
    c.execute("SELECT COUNT(*) FROM leads")
    stats['total'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE dm_sent=1")
    stats['contacted'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE whatsapp_sent=1")
    stats['whatsapp'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE replied=1")
    stats['replied'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE dm_sent=0")
    stats['pending'] = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM leads WHERE phone IS NOT NULL AND phone != ''")
    stats['with_phone'] = c.fetchone()[0]
    conn.close()
    return stats
