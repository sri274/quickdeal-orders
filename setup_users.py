"""Create the two login users with salted PBKDF2 password hashes (B8)."""
import os
import sqlite3
from repository import SqliteOrderRepository
from service import hash_password, BASE_DIR

USERS = [
    ("meera", "Meera@123", "CLERK"),
    ("karthik", "Karthik@123", "MANAGER"),
]

conn = sqlite3.connect(os.path.join(BASE_DIR, "quickdeal.db"))
repo = SqliteOrderRepository(conn)
conn.execute("DELETE FROM users")
for username, password, role in USERS:
    repo.add_user(username, hash_password(password), role)
    print(f"User {username} ({role}) created")
conn.commit()
conn.close()