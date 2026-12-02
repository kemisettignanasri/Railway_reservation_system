
import sqlite3
import secrets
from datetime import datetime

DB_NAME = "railway.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trains (
            train_id INTEGER PRIMARY KEY AUTOINCREMENT,
            train_number TEXT UNIQUE,
            train_name TEXT,
            source TEXT,
            destination TEXT,
            departure TEXT,
            arrival TEXT,
            fare REAL,
            total_seats INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS seat_inventory (
            train_id INTEGER,
            journey_date TEXT,
            available_seats INTEGER,
            PRIMARY KEY (train_id, journey_date),
            FOREIGN KEY (train_id) REFERENCES trains(train_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            pnr TEXT PRIMARY KEY,
            train_id INTEGER,
            journey_date TEXT,
            total_fare REAL,
            status TEXT,
            created_at TEXT,
            FOREIGN KEY (train_id) REFERENCES trains(train_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS passengers (
            passenger_id INTEGER PRIMARY KEY AUTOINCREMENT,
            pnr TEXT,
            name TEXT,
            age INTEGER,
            gender TEXT,
            FOREIGN KEY (pnr) REFERENCES bookings(pnr)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM trains")

    if cursor.fetchone()[0] == 0:

        train_data = [
            ("12727", "Godavari Express", "Vijayawada",
             "Hyderabad", "20:00", "06:00", 450, 100),

            ("12709", "Simhapuri Express", "Vijayawada",
             "Chennai", "22:00", "08:00", 500, 100),

            ("12615", "Grand Trunk Express", "Chennai",
             "Hyderabad", "17:00", "07:00", 650, 100),

            ("12704", "Falaknuma Express", "Hyderabad",
             "Bangalore", "16:00", "06:00", 550, 100),

            ("12805", "Janmabhoomi Express", "Vijayawada",
             "Bangalore", "18:00", "08:00", 600, 100)
        ]

        cursor.executemany("""
            INSERT INTO trains
            (train_number, train_name, source, destination,
             departure, arrival, fare, total_seats)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, train_data)

    conn.commit()
    conn.close()


def get_trains(source, destination, journey_date):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM trains
        WHERE source = ? AND destination = ?
    """, (source, destination))

    trains = cursor.fetchall()

    for train in trains:
        cursor.execute("""
            INSERT OR IGNORE INTO seat_inventory
            (train_id, journey_date, available_seats)
            VALUES (?, ?, ?)
        """, (
            train["train_id"],
            journey_date,
            train["total_seats"]
        ))

    conn.commit()

    result = []

    for train in trains:
        cursor.execute("""
            SELECT available_seats FROM seat_inventory
            WHERE train_id = ? AND journey_date = ?
        """, (train["train_id"], journey_date))

        seats = cursor.fetchone()["available_seats"]

        result.append({
            "train_id": train["train_id"],
            "train_number": train["train_number"],
            "train_name": train["train_name"],
            "source": train["source"],
            "destination": train["destination"],
            "departure": train["departure"],
            "arrival": train["arrival"],
            "fare": train["fare"],
            "available_seats": seats
        })

    conn.close()
    return result


def book_ticket(train_id, journey_date, passenger_list):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT fare FROM trains WHERE train_id = ?
        """, (train_id,))

        train = cursor.fetchone()

        if not train:
            raise ValueError("Train not found")

        count = len(passenger_list)

        cursor.execute("""
            UPDATE seat_inventory
            SET available_seats = available_seats - ?
            WHERE train_id = ?
            AND journey_date = ?
            AND available_seats >= ?
        """, (count, train_id, journey_date, count))

        if cursor.rowcount == 0:
            raise ValueError("Not enough seats available")

        total_fare = train["fare"] * count
        pnr = secrets.token_hex(4).upper()

        cursor.execute("""
            INSERT INTO bookings
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            pnr,
            train_id,
            journey_date,
            total_fare,
            "CONFIRMED",
            datetime.now().isoformat(timespec="seconds")
        ))

        for passenger in passenger_list:
            cursor.execute("""
                INSERT INTO passengers
                (pnr, name, age, gender)
                VALUES (?, ?, ?, ?)
            """, (
                pnr,
                passenger["name"],
                passenger["age"],
                passenger["gender"]
            ))

        conn.commit()
        return pnr

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_booking(pnr):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT b.*, t.train_number, t.train_name,
               t.source, t.destination,
               t.departure, t.arrival
        FROM bookings b
        JOIN trains t ON b.train_id = t.train_id
        WHERE b.pnr = ?
    """, (pnr,))

    booking = cursor.fetchone()

    if booking:
        booking = dict(booking)

        cursor.execute("""
            SELECT name, age, gender
            FROM passengers WHERE pnr = ?
        """, (pnr,))

        booking["passengers"] = [
            dict(row) for row in cursor.fetchall()
        ]

    conn.close()
    return booking


def get_booking_history():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT b.pnr, b.journey_date, b.total_fare, b.status, b.created_at,
               t.train_number, t.train_name, t.source, t.destination,
               COUNT(p.passenger_id) AS passenger_count
        FROM bookings b
        JOIN trains t ON b.train_id = t.train_id
        LEFT JOIN passengers p ON b.pnr = p.pnr
        GROUP BY b.pnr
        ORDER BY b.created_at DESC
    """)

    bookings = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return bookings


def cancel_ticket(pnr):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT * FROM bookings WHERE pnr = ?
        """, (pnr,))

        booking = cursor.fetchone()

        if not booking:
            raise ValueError("Invalid PNR number")

        if booking["status"] == "CANCELLED":
            raise ValueError("Ticket is already cancelled")

        cursor.execute("""
            SELECT COUNT(*) FROM passengers WHERE pnr = ?
        """, (pnr,))

        passenger_count = cursor.fetchone()[0]

        cursor.execute("""
            UPDATE seat_inventory
            SET available_seats = available_seats + ?
            WHERE train_id = ? AND journey_date = ?
        """, (
            passenger_count,
            booking["train_id"],
            booking["journey_date"]
        ))

        cursor.execute("""
            UPDATE bookings
            SET status = 'CANCELLED'
            WHERE pnr = ?
        """, (pnr,))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
