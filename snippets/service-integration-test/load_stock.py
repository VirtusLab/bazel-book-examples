"""Creates the database and puts the first products into it."""

import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as database:
    database.execute("CREATE TABLE stock (name TEXT PRIMARY KEY, pieces INTEGER)")
    database.execute("INSERT INTO stock VALUES ('keyboard', 3)")
print("database is ready")
