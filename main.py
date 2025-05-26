import sqlite3
import customtkinter
import os

root = customtkinter.CTk()
root.title("Crypto Tracker")

DB_PATH = "cryptoTracker.db"

def CreateDatabase():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS CRYPTOCURRENCY_T(
            CryptoID INTEGER PRIMARY KEY,
            SYMBOL VARCHAR(10),
            Price REAL
        )
    """)

    conn.commit()
    conn.close()

CreateDatabase()