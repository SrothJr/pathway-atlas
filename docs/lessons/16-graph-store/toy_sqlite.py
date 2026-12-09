"""Lesson 16 toy: SQLite basics for an edge table (stdlib sqlite3, in memory, nothing written to disk).

Run: uv run python docs/lessons/16-graph-store/toy_sqlite.py
"""

import sqlite3

db = sqlite3.connect(":memory:")  # a whole database in RAM; gone when the script ends
db.execute("""
CREATE TABLE edges (
    before_id TEXT NOT NULL,                 -- learn this first ...
    after_id  TEXT NOT NULL,                 -- ... before this
    type      TEXT NOT NULL CHECK (type IN ('prerequisite', 'stepping_stone')),
    reason    TEXT NOT NULL,
    PRIMARY KEY (before_id, after_id, type), -- the same edge can't be stored twice
    CHECK (before_id <> after_id)            -- no self-loops
)""")
db.executemany("INSERT INTO edges VALUES (?, ?, ?, ?)", [
    ("programming basics", "Python", "prerequisite", "toy"),
    ("Python", "Django", "prerequisite", "toy"),
    ("SQL", "Django", "prerequisite", "toy"),
])

for bad in [("Python", "Django", "prerequisite", "dup"),       # breaks PRIMARY KEY
            ("Git", "Git", "prerequisite", "self"),            # breaks CHECK
            ("Git", "GitHub", "is_a", "wrong type")]:          # breaks CHECK on type
    try:
        db.execute("INSERT INTO edges VALUES (?, ?, ?, ?)", bad)
    except sqlite3.IntegrityError as e:
        print(f"rejected {bad[:3]}: {e}")

print("direct prerequisites of Django:",
      [r[0] for r in db.execute("SELECT before_id FROM edges WHERE after_id = ? ORDER BY 1", ("Django",))])

# A recursive query walks the graph inside SQL: everything Django needs, at any depth.
rows = db.execute("""
WITH RECURSIVE needs(id) AS (
    SELECT before_id FROM edges WHERE after_id = 'Django'
    UNION
    SELECT e.before_id FROM edges e JOIN needs n ON e.after_id = n.id
) SELECT id FROM needs ORDER BY id""").fetchall()
print("everything Django needs:", [r[0] for r in rows])
print("note: SQL constraints can't see cycles (A->B, B->A are two valid rows); Python checks that.")
