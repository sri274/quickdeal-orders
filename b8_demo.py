"""B8 demo: passwords are stored as salted hashes, never as plain text."""
import os
import sqlite3
from service import hash_password, BASE_DIR

conn = sqlite3.connect(os.path.join(BASE_DIR, "quickdeal.db"))

print("=== users table ===")
for username, role, password_hash in conn.execute(
        "SELECT username, role, password_hash FROM users"):
    print(f"{username} | {role} | {password_hash}")

print("\n=== Same password hashed for two users ===")
hash_a = hash_password("Same@123")
hash_b = hash_password("Same@123")
print("User A:", hash_a)
print("User B:", hash_b)
print("Hashes are different:", hash_a != hash_b)

conn.close()