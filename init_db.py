import sqlite3

conn = sqlite3.connect("database.db")
with open("schema.sql") as f:
    conn.executescript(f.read())
conn.commit()
conn.close()

print("Banco de dados criado com sucesso!")