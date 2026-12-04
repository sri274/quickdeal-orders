import sqlite3

con = sqlite3.connect("quickdeal.db")
con.execute("PRAGMA foreign_keys = ON")

print("PRAGMA foreign_keys =", con.execute("PRAGMA foreign_keys").fetchone()[0])

tables = [r[0] for r in con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
print("Tables:", ", ".join(tables))

for t in tables:
    print("\n=== " + t + " ===")
    print("column | type | notnull | default | pk")
    for cid, name, ctype, notnull, dflt, pk in con.execute(f"PRAGMA table_info({t})"):
        print(f"{name} | {ctype} | {notnull} | {dflt} | {pk}")
    for fk in con.execute(f"PRAGMA foreign_key_list({t})"):
        print(f"FOREIGN KEY: {fk[3]} -> {fk[2]}({fk[4]})")

con.close()