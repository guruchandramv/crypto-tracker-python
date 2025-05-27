import sqlite3
import customtkinter
import os
import requests

root = customtkinter.CTk()
root.title("Crypto Tracker")

DB_PATH = "cryptoTracker.db"
BINANCE_BASE = "https://api.binance.com/api/v3"
CRYPTO_SYMBOLS = {
    "bitcoin":"BTCUSDT",
    "ethereum":"ETHUSDT",
    "solana":"SOLUSDT"
}

def binance_get(endpoint, params=None):

    response = requests.get(
        BINANCE_BASE + endpoint,
        params=params
    )

    return response.json()

def fetch_current_prices():

    result = {}

    for coin,symbol in CRYPTO_SYMBOLS.items():

        data = binance_get(
            "/ticker/24hr",
            {"symbol":symbol}
        )

        result[coin] = {
            "price_usd":float(data["lastPrice"])
        }

    return result
    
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