"""Sample data of the Music School Booking System (generated, deterministic).

Writes the same data twice:
    db/02_seed.sql          INSERT statements for PostgreSQL (loaded by docker-entrypoint-initdb.d)
    graph/01_import.cypher  nodes and relationships for Neo4j (lessons become nodes)

The school has a fixed weekly timetable (27 lessons a week) from 2026-09-01 to 2026-12-18.
The data are a snapshot taken on 2026-11-24: earlier lessons have a known outcome, written
out per timetable slot below; lessons from 2026-11-24 on are booked.  Birth dates and
payment methods come from a seeded random generator, so every run gives the same files.

usage:  python db/generate_data.py
"""
import random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STUDENTS = [
    ("Anna", "Novak"), ("Petr", "Svoboda"), ("Jan", "Novotny"), ("Lucie", "Dvorak"),
    ("Jakub", "Cerny"), ("Eva", "Prochazka"), ("Klara", "Vesely"), ("Martin", "Horak"),
    ("Tereza", "Nemec"), ("Ema", "Marek"), ("David", "Pokorny"), ("Filip", "Pospisil"),
    ("Sofie", "Hajek"), ("Nela", "Kral"), ("Adam", "Jelinek"), ("Ondrej", "Ruzicka"),
    ("Barbora", "Benes"), ("Lukas", "Fiala"), ("Karolina", "Sedlacek"), ("Vojtech", "Dolezal"),
]
TEACHERS = [  # first name, last name, hourly rate (CZK)
    ("Jana", "Mala", 600), ("Pavel", "Zeman", 700), ("Hana", "Cermak", 800),
    ("Marie", "Kolar", 550), ("Milan", "Urban", 500), ("Jiri", "Navratil", 650),
]
ROOMS = [("Room A", 2), ("Room B", 2), ("Room C", 3), ("Room D", 4), ("Studio", 6)]

FIRST_DAY, LAST_DAY = date(2026, 9, 1), date(2026, 12, 18)
SNAPSHOT = date(2026, 11, 24)  # lessons before this day are history, the rest is booked

# Weekly timetable.  The last column is the outcome of the 12 lessons of the slot before
# the snapshot, oldest first:
#   +    completed and paid          1-5  completed, paid and rated (feedback)
#   -    completed, not paid yet     x    cancelled
TIMETABLE = [
    # day    time     room      min  student              teacher     past lessons
    ("Mon", "14:00", "Room A", 60, "Sofie Hajek",       "Zeman",    "4+5+++x+444+"),
    ("Mon", "15:00", "Room A", 60, "Barbora Benes",     "Kolar",    "++-3++4++54x"),
    ("Mon", "18:00", "Room A", 60, "Petr Svoboda",      "Urban",    "+++3-++5+34+"),
    ("Mon", "19:00", "Room A", 45, "David Pokorny",     "Cermak",   "+5+++++-5+54"),
    ("Tue", "14:00", "Room A", 60, "Ema Marek",         "Mala",     "+45+4++-+++x"),
    ("Tue", "15:00", "Room A", 60, "Adam Jelinek",      "Cermak",   "+x+54++++--5"),
    ("Tue", "15:00", "Room B", 45, "Ondrej Ruzicka",    "Mala",     "++x3-+++5+4-"),
    ("Tue", "15:00", "Room C", 60, "Vojtech Dolezal",   "Navratil", "++-44--55++5"),
    ("Tue", "18:00", "Room C", 90, "Adam Jelinek",      "Mala",     "x44++5+++4+5"),
    ("Tue", "19:00", "Room A", 30, "Anna Novak",        "Urban",    "-4+x++++244+"),
    ("Wed", "14:00", "Room A", 45, "Klara Vesely",      "Zeman",    "+5+x54+5+-+3"),
    ("Wed", "15:00", "Room A", 45, "Anna Novak",        "Mala",     "+45-5+5+++-+"),
    ("Wed", "15:00", "Room B", 45, "Filip Pospisil",    "Navratil", "+5+++++4-+++"),
    ("Wed", "15:00", "Room D", 90, "Eva Prochazka",     "Kolar",    "4453-x34+5++"),
    ("Wed", "18:00", "Room A", 45, "Ema Marek",         "Cermak",   "5+++x+++5555"),
    ("Wed", "19:00", "Room A", 30, "Nela Kral",         "Zeman",    "+5++++-x+-++"),
    ("Thu", "14:00", "Room A", 60, "Karolina Sedlacek", "Mala",     "++3+4++++5x+"),
    ("Thu", "15:00", "Room A", 45, "Jan Novotny",       "Urban",    "5++5x345x44+"),
    ("Thu", "15:00", "Room B", 30, "Lukas Fiala",       "Kolar",    "+++-22+-+xx4"),
    ("Thu", "18:00", "Room A", 45, "Vojtech Dolezal",   "Zeman",    "44++4xxx+54+"),
    ("Thu", "19:00", "Room A", 30, "Martin Horak",      "Mala",     "5+-54-+++4x5"),
    ("Fri", "14:00", "Room A", 90, "Nela Kral",         "Kolar",    "+4-34444+334"),
    ("Fri", "14:00", "Room B", 30, "Jakub Cerny",       "Cermak",   "555+55+++x-x"),
    ("Fri", "15:00", "Studio", 90, "Tereza Nemec",      "Mala",     "x5x+++x+x++-"),
    ("Fri", "18:00", "Room A", 60, "Lucie Dvorak",      "Zeman",    "43+4+++++5+4"),
    ("Fri", "18:00", "Room B", 30, "Petr Svoboda",      "Cermak",   "+x+5xxx4+++5"),
    ("Fri", "19:00", "Room A", 45, "Karolina Sedlacek", "Zeman",    "5-+43++++++4"),
]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
COMMENTS = {5: "Excellent lesson", 4: "Good lesson", 3: "OK", 2: "Too fast for me", 1: "Not satisfied"}


def build():
    """Return the rows of all tables; ids are the 1-based positions (SERIAL order)."""
    rng = random.Random(2026)
    student_id = {f"{f} {l}": i for i, (f, l) in enumerate(STUDENTS, 1)}
    teacher_id = {l: i for i, (f, l, r) in enumerate(TEACHERS, 1)}
    room_id = {n: i for i, (n, c) in enumerate(ROOMS, 1)}
    rate = {l: r for f, l, r in TEACHERS}

    students = []
    for first, last in STUDENTS:
        birth = date(2000, 1, 1) + timedelta(days=rng.randrange(15 * 365))
        students.append((first, last, f"{first}.{last}@mail.cz".lower(), birth))
    teachers = [(f, l, f"{f}.{l}@musicschool.cz".lower(), r) for f, l, r in TEACHERS]

    lessons = []
    for day, hhmm, room, minutes, student, teacher, past in TIMETABLE:
        d = FIRST_DAY + timedelta(days=(WEEKDAYS.index(day) - FIRST_DAY.weekday()) % 7)
        outcomes = iter(past)
        while d <= LAST_DAY:
            start = datetime.combine(d, datetime.strptime(hhmm, "%H:%M").time())
            outcome = next(outcomes) if d < SNAPSHOT else "b"
            lessons.append(dict(start=start, student=student_id[student], teacher=teacher_id[teacher],
                                room=room_id[room], minutes=minutes, outcome=outcome,
                                rate=rate[teacher]))
            d += timedelta(days=7)
        assert next(outcomes, None) is None, f"{day} {hhmm} {room}: wrong number of past lessons"
    lessons.sort(key=lambda l: (l["start"], l["room"]))

    payments, feedback, notifications = [], [], []
    for lesson_id, l in enumerate(lessons, 1):
        o = l["outcome"]
        l["status"] = {"b": "booked", "x": "cancelled"}.get(o, "completed")
        l["paid"] = l["rating"] = None
        if o == "+" or o.isdigit():
            l["paid"] = l["rate"] * l["minutes"] / 60  # price = (rate * duration) / 60
            paid_at = l["start"] + timedelta(minutes=l["minutes"] + 10)
            payments.append((lesson_id, l["paid"], rng.choice(["card", "cash"]), paid_at))
        if o.isdigit():
            l["rating"] = int(o)
            feedback.append((lesson_id, l["rating"], COMMENTS[l["rating"]]))
        notifications.append((lesson_id, "booking", l["start"] - timedelta(days=7)))
        if o == "x":
            notifications.append((lesson_id, "cancellation", l["start"] - timedelta(days=1)))
    return students, teachers, lessons, payments, feedback, notifications


def q(v):
    """SQL literal."""
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    if isinstance(v, datetime):
        return f"'{v:%Y-%m-%d %H:%M}'"
    if isinstance(v, date):
        return f"'{v:%Y-%m-%d}'"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def insert(table, columns, rows):
    values = ",\n".join("(" + ", ".join(q(v) for v in row) + ")" for row in rows)
    return f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n{values};\n"


def write_sql(students, teachers, lessons, payments, feedback, notifications):
    parts = [
        "-- Music School Booking System - sample data, generated by db/generate_data.py (do not edit)\n"
        f"-- {len(students)} students, {len(teachers)} teachers, {len(ROOMS)} rooms, {len(lessons)} lessons, "
        f"{len(payments)} payments, {len(feedback)} feedbacks, {len(notifications)} notifications\n",
        insert("student", ["first_name", "last_name", "email", "birth_date"], students),
        insert("teacher", ["first_name", "last_name", "email", "hourly_rate"], teachers),
        insert("room", ["name", "capacity"], ROOMS),
        insert("lesson", ["student_id", "teacher_id", "room_id", "start_time", "duration_min", "status"],
               [(l["student"], l["teacher"], l["room"], l["start"], l["minutes"], l["status"]) for l in lessons]),
        insert("payment", ["lesson_id", "amount", "method", "paid_at"], payments),
        insert("feedback", ["lesson_id", "rating", "comment"], feedback),
        insert("notification", ["lesson_id", "type", "sent_at"], notifications),
        "-- planner statistics for the queries in 03_queries.sql\nANALYZE;\n",
    ]
    (ROOT / "db" / "02_seed.sql").write_text("\n".join(parts), encoding="utf-8", newline="\n")


def c(v):
    """Cypher literal."""
    if v is None:
        return "null"
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if isinstance(v, float):
        return repr(v)
    return str(v)


def unwind(rows, create):
    """One UNWIND statement over a list of maps; a missing key (no payment / rating) reads as null."""
    maps = ",\n".join("  {" + ", ".join(f"{k}: {c(v)}" for k, v in row.items() if v is not None) + "}"
                      for row in rows)
    return f"UNWIND [\n{maps}\n] AS row\n{create};\n"


def write_cypher(students, teachers, lessons):
    parts = [
        "// Music School Booking System - graph data, generated by db/generate_data.py (do not edit)\n"
        "// Same data as db/02_seed.sql: rows of lesson become nodes, foreign keys become\n"
        "// relationships; payment and feedback become the optional properties paidAmount, rating.\n",
        "MATCH (n) DETACH DELETE n;\n",
        "CREATE CONSTRAINT student_id IF NOT EXISTS FOR (s:Student) REQUIRE s.id IS UNIQUE;\n"
        "CREATE CONSTRAINT teacher_id IF NOT EXISTS FOR (t:Teacher) REQUIRE t.id IS UNIQUE;\n"
        "CREATE CONSTRAINT room_id IF NOT EXISTS FOR (r:Room) REQUIRE r.id IS UNIQUE;\n"
        "CREATE CONSTRAINT lesson_id IF NOT EXISTS FOR (l:Lesson) REQUIRE l.id IS UNIQUE;\n",
        unwind([{"id": i, "name": f"{s[0]} {s[1]}"} for i, s in enumerate(students, 1)],
               "CREATE (:Student {id: row.id, name: row.name})"),
        unwind([{"id": i, "name": f"{t[0]} {t[1]}", "hourlyRate": float(t[3])} for i, t in enumerate(teachers, 1)],
               "CREATE (:Teacher {id: row.id, name: row.name, hourlyRate: row.hourlyRate})"),
        unwind([{"id": i, "name": n, "capacity": cap} for i, (n, cap) in enumerate(ROOMS, 1)],
               "CREATE (:Room {id: row.id, name: row.name, capacity: row.capacity})"),
        unwind([{"id": i, "student": l["student"], "teacher": l["teacher"], "room": l["room"],
                 "start": f"{l['start']:%Y-%m-%dT%H:%M}", "durationMin": l["minutes"], "status": l["status"],
                 "paidAmount": l["paid"], "rating": l["rating"]} for i, l in enumerate(lessons, 1)],
               "MATCH (s:Student {id: row.student}), (t:Teacher {id: row.teacher}), (r:Room {id: row.room})\n"
               "CREATE (s)-[:BOOKED]->(l:Lesson {id: row.id, start: localdatetime(row.start), durationMin: row.durationMin,\n"
               "                                 status: row.status, paidAmount: row.paidAmount, rating: row.rating})\n"
               "       -[:WITH]->(t),\n"
               "       (l)-[:IN]->(r)"),
    ]
    (ROOT / "graph" / "01_import.cypher").write_text("\n".join(parts), encoding="utf-8", newline="\n")


def main():
    students, teachers, lessons, payments, feedback, notifications = build()
    write_sql(students, teachers, lessons, payments, feedback, notifications)
    write_cypher(students, teachers, lessons)
    print(f"{len(students)} students, {len(teachers)} teachers, {len(ROOMS)} rooms, {len(lessons)} lessons, "
          f"{len(payments)} payments, {len(feedback)} feedbacks, {len(notifications)} notifications")


if __name__ == "__main__":
    main()
