import os
import subprocess
import sqlite3
import time
from datetime import datetime
from threading import Thread
import requests
import customtkinter
from customtkinter import CTkFont
from PIL import Image
from TkToolTip import ToolTip
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import matplotlib

USD_TO_INR = 97
gCurrencyMode = "INR"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def load_image(filename, size=(50, 50)):
    """Try assets folder next to the script, else return a placeholder."""
    candidates = [
        os.path.join(SCRIPT_DIR, "assets", filename),
        os.path.join(SCRIPT_DIR, filename),
    ]
    for p in candidates:
        if os.path.exists(p):
            return customtkinter.CTkImage(Image.open(p), size=size)
    # Fallback – tiny blank white image so the app still runs without assets
    placeholder = Image.new("RGBA", size, (60, 60, 60, 255))
    return customtkinter.CTkImage(placeholder, size=size)
    
gUSD_Image = load_image("usd.png", (25, 25))
gINR_Image = load_image("inr.png", (25, 25))
gCurrencyBtn = None
gDEV_Image = load_image("dev2.png", (35, 25))
matplotlib.rcParams['figure.facecolor'] = '#0d0d0d'
matplotlib.rcParams['axes.facecolor']   = '#1a1a2e'
matplotlib.rcParams['text.color']       = '#e0e0e0'
matplotlib.rcParams['axes.labelcolor']  = '#e0e0e0'
matplotlib.rcParams['xtick.color']      = '#e0e0e0'
matplotlib.rcParams['ytick.color']      = '#e0e0e0'
gCryptosHDatas = {}
# ── screen geometry ────────────────────────────────────────
try:
    from win32api import GetSystemMetrics
    SCREEN_W = GetSystemMetrics(0)
    SCREEN_H = GetSystemMetrics(1)
except Exception:
    SCREEN_W, SCREEN_H = 1920, 1080

gWidth  = 320
gHeight = int(SCREEN_H * 0.55)

# ── theme & fonts ──────────────────────────────────────────
customtkinter.set_appearance_mode("Dark")
customtkinter.set_default_color_theme("blue")

NEON_GOLD   = "#FFD700"
NEON_GREEN  = "#00FF88"
NEON_BLUE   = "#00BFFF"
NEON_ORANGE = "#FF6B35"
BG_DARK     = "#0d0d0d"
BG_CARD     = "#1a1a2e"
BG_PANEL    = "#16213e"
ACCENT      = "#0f3460"

root = customtkinter.CTk()
root.title("₿ ⟨ CRYPTO TRACKER ⟩")
root.geometry(f"{gWidth}x{gHeight}")
root.configure(fg_color=BG_DARK)
root.resizable(False, True)

cFont      = CTkFont(family='Consolas',  size=18, weight='bold')
cFontTitle = CTkFont(family='Consolas',  size=19, weight='bold')
cFontVal   = CTkFont(family='Consolas',  size=20, weight='bold')

def format_price(usd_price):
    if gCurrencyMode == "INR": return f"₹{usd_price * USD_TO_INR:,.2f}"
    else: return f"${usd_price:,.2f}"
    
def RefreshCurrencyDisplay():
    for coin_id in cryptosList:
        hdata = gCryptosHDatas.get(coin_id, {})
        prices = hdata.get("prices", [])

        if prices:
            COIN_VARS[coin_id].set(
                format_price(prices[-1])
            )

# ── image helper (path-independent) ───────────────────────
gAPP_Image = load_image("appearance.png", (20, 25))

# ── crypto list (only active coins) ───────────────────────
# Indices:  0=bitcoin  1=cardano  2=ethereum  3=ripple  4=solana
# ── crypto list (Binance symbols) ───────────────────────
CRYPTO_SYMBOLS = {

    "bitcoin": "BTCUSDT",
    "ethereum": "ETHUSDT",
    "binancecoin": "BNBUSDT",
    "solana": "SOLUSDT",
    "ripple": "XRPUSDT",
    "cardano": "ADAUSDT",
    "dogecoin": "DOGEUSDT",
    "polygon": "MATICUSDT",
    "litecoin": "LTCUSDT",
    "tron": "TRXUSDT",
    "polkadot": "DOTUSDT",
    "chainlink": "LINKUSDT",
    "avalanche": "AVAXUSDT",
    "shibainu": "SHIBUSDT",
    "uniswap": "UNIUSDT",
    "bitcoincash": "BCHUSDT",
    "stellar": "XLMUSDT",
    "near": "NEARUSDT",
    "aptos": "APTUSDT",
    "arbitrum": "ARBUSDT",
}

cryptosList = list(CRYPTO_SYMBOLS.keys())

CRYPTO_LABELS = {

    "bitcoin":      ("BTC", "#F7931A"),
    "ethereum":     ("ETH", "#627EEA"),
    "binancecoin":  ("BNB", "#F3BA2F"),
    "solana":       ("SOL", "#00FFA3"),
    "ripple":       ("XRP", "#00AAE4"),
    "cardano":      ("ADA", "#2A71D0"),
    "dogecoin":     ("DOGE", "#C2A633"),
    "polygon":      ("MATIC", "#8247E5"),
    "litecoin":     ("LTC", "#B8B8B8"),
    "tron":         ("TRX", "#FF0013"),
    "polkadot":     ("DOT", "#E6007A"),
    "chainlink":    ("LINK", "#2A5ADA"),
    "avalanche":    ("AVAX", "#E84142"),
    "shibainu":     ("SHIB", "#FF6B00"),
    "uniswap":      ("UNI", "#FF007A"),
    "bitcoincash":  ("BCH", "#8DC351"),
    "stellar":      ("XLM", "#14B5D1"),
    "near":         ("NEAR", "#FFFFFF"),
    "aptos":        ("APT", "#AAAAAA"),
    "arbitrum":     ("ARB", "#28A0F0"),
}
COIN_VARS = {
    coin_id: customtkinter.StringVar(value="--")
    for coin_id in cryptosList
}
# ── database ───────────────────────────────────────────────
DB_PATH = os.path.join(SCRIPT_DIR, "cryptoTracker.db")

def openFile(filepath, mode):
    try:
        with open(filepath, mode):
            pass
        return True
    except Exception:
        return False

if openFile(DB_PATH, "r+"):
    try:
        os.remove(DB_PATH)
    except Exception:
        pass

def CreateDatabase():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS CRYPTOCURRENCY_T (
            CryptoID   INTEGER PRIMARY KEY,
            SYMBOL     VARCHAR(10) NOT NULL UNIQUE,
            Price      REAL,
            LastUpdated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def PrintCryptoCurrencyTable():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT * FROM CRYPTOCURRENCY_T")
    for row in cursor.fetchall():
        print(f"ID:{row[0]}  SYM:{row[1]}  Price:{row[2]}  Updated:{row[3]}")
    conn.close()

# ── Binance API ──────────────────────────────────────────
BINANCE_BASE = "https://api.binance.com/api/v3"

def binance_get(endpoint, params=None, retries=3):
    url = f"{BINANCE_BASE}{endpoint}"

    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=10)

            if response.status_code == 200:
                return response.json()

            print(f"Binance API Error {response.status_code} → Attempt {attempt+1}")

        except Exception as e:
            print(f"Binance Request Error: {e}")

        time.sleep(1)

    return None


def fetch_current_prices():
    """
    Fetch live prices + 24h statistics from Binance.
    """

    result = {}

    for coin_id, symbol in CRYPTO_SYMBOLS.items():
        data = binance_get("/ticker/24hr", {"symbol": symbol})

        if not data:
            continue

        result[coin_id] = {
            "price_usd": float(data.get("lastPrice", 0)),
            "market_cap": 0,
            "volume_24h": float(data.get("quoteVolume", 0)),
            "change_24h": float(data.get("priceChangePercent", 0)),
        }

    return result


# Historical cache
# {coin_id: {dates, prices, market_caps, total_volumes}}
gCryptosHDatas = {}

def FetchAllHistoricalDatas():
    """
    Fetch 7-day hourly candlestick data from Binance.
    """

    global gCryptosHDatas

    for coin_id, symbol in CRYPTO_SYMBOLS.items():

        data = binance_get(
            "/klines",
            {
                "symbol": symbol,
                "interval": "1h",
                "limit": 168
            }
        )

        if not data:
            print(f"✗ Failed loading history for {coin_id}")
            continue

        dates = []
        prices = []
        volumes = []

        for candle in data:
            dates.append(datetime.fromtimestamp(candle[0] / 1000))
            prices.append(float(candle[4]))
            volumes.append(float(candle[7]))

        gCryptosHDatas[coin_id] = {
            "dates": dates,
            "prices": prices,
            "market_caps": [0] * len(prices),
            "total_volumes": volumes,
        }

        print(f"✓ {coin_id} history loaded ({len(prices)} points)")



def FetchHistoricalDataByName(coin_id):
    """
    Fetch fresh historical data for one coin.
    """

    symbol = CRYPTO_SYMBOLS[coin_id]

    data = binance_get(
        "/klines",
        {
            "symbol": symbol,
            "interval": "1h",
            "limit": 168
        }
    )

    if not data:
        return {}

    dates = []
    prices = []
    volumes = []

    for candle in data:
        dates.append(datetime.fromtimestamp(candle[0] / 1000))
        prices.append(float(candle[4]))
        volumes.append(float(candle[7]))

    return {
        coin_id: {
            "dates": dates,
            "prices": prices,
            "market_caps": [0] * len(prices),
            "total_volumes": volumes,
        }
    }
# ── DB initialisation flag ─────────────────────────────────
gbInitializeDB = True

def FetchAllCryptoPrices():
    global gbInitializeDB
    global gCryptosHDatas

    # 1. Fetch historical data in a thread (blocks until done)
    t = Thread(target=FetchAllHistoricalDatas)
    t.start()
    t.join()

    # 2. Extract latest price safely for each active coin
    prices_db = {}
    for i, coin_id in enumerate(cryptosList):
        hdata = gCryptosHDatas.get(coin_id, {})
        price_list = hdata.get("prices", [])
        if price_list:
            prices_db[coin_id] = price_list[-1]
            COIN_VARS[coin_id].set(f"{price_list[-1]*USD_TO_INR:,.2f}")
        else:
            prices_db[coin_id] = 0
            COIN_VARS[coin_id].set("N/A")

    # 3. Insert into DB once
    if gbInitializeDB and prices_db:
        
        conn = sqlite3.connect(DB_PATH)
        conn.execute("DELETE FROM CRYPTOCURRENCY_T")   # fresh start each run
        now = datetime.now().isoformat()
        for i, coin_id in enumerate(cryptosList):
            conn.execute(
                "INSERT OR REPLACE INTO CRYPTOCURRENCY_T (CryptoID, SYMBOL, Price, LastUpdated) VALUES (?,?,?,?)",
                (i, CRYPTO_LABELS[coin_id][0], prices_db[coin_id], now)
            )
        conn.commit()
        conn.close()
        gbInitializeDB = False
        PrintCryptoCurrencyTable()

def FetchPricesThread():
    Thread(target=FetchAllCryptoPrices, daemon=True).start()

# ══════════════════════════════════════════════════════════
#  APPEARANCE TOGGLE
# ══════════════════════════════════════════════════════════
bAppearance = False
def ToggleAppearance():

    global bAppearance
    global gCurrencyMode
    global gCurrencyBtn

    # Toggle theme
    mode = "Light" if not bAppearance else "Dark"
    customtkinter.set_appearance_mode(mode)
    bAppearance = not bAppearance

    # Toggle currency
    gCurrencyMode = "USD" if gCurrencyMode == "INR" else "INR"

    # Update button image
    if gCurrencyBtn:
        next_img = gUSD_Image if gCurrencyMode == "INR" else gINR_Image
        gCurrencyBtn.configure(image=next_img)

    RefreshCurrencyDisplay()
    
# ══════════════════════════════════════════════════════════
#  HELPER WINDOWS
# ══════════════════════════════════════════════════════════
def CreateChildWND(parent, title, width, height):
    w = customtkinter.CTkToplevel(parent)
    w.geometry(f"{width}x{height}")
    w.title(title)
    w.configure(fg_color=BG_DARK)
    return w

def style_child_header(window, coin_name, coin_color, symbol):
    """Add a styled header banner to a coin detail window."""
    header = customtkinter.CTkFrame(window, fg_color=BG_PANEL, corner_radius=0, height=54)
    header.pack(fill="x", side="top")
    customtkinter.CTkLabel(
        header,
        text=f"  {symbol}  {coin_name.upper()}",
        font=cFontTitle,
        text_color=coin_color,
    ).pack(side="left", padx=12, pady=10)
    return header

# ══════════════════════════════════════════════════════════
#  MODERN BAR CHART  (matplotlib embedded)
# ══════════════════════════════════════════════════════════
BAR_PALETTE = [NEON_GOLD, NEON_BLUE, NEON_GREEN, NEON_ORANGE, "#FF69B4"]

def Draw_ModernBarChart(parent_frame, data: dict, coin_name: str, coin_color: str):
    """
    Draws a modern bar chart inside a CTkFrame using matplotlib.
    `data` = {"Label": value, ...}
    """
    labels = list(data.keys())
    values = list(data.values())

    fig, ax = plt.subplots(figsize=(5.2, 4.0), dpi=95)
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_CARD)

    bars = ax.bar(labels, values, color=BAR_PALETTE[:len(labels)],
                  edgecolor="#ffffff22", linewidth=0.6, width=0.55)

    for bar, val in zip(bars, values):
        if labels[0] == "Price (₹)" and bar == bars[0]: label_text = f"₹{val:,.0f}"
        elif labels[0] == "Price ($)" and bar == bars[0]: label_text = f"${val:,.2f}"
        else: label_text = f"{val:,.2f}"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() * 1.015,
            label_text,
            ha='center', va='bottom',
            color='white', fontsize=8, fontweight='bold'
        )

    ax.set_title(f"{coin_name.upper()}  –  SNAPSHOT", color=coin_color,
                 fontsize=12, fontweight='bold', pad=10)
    ax.tick_params(axis='x', labelsize=9, labelcolor='#cccccc')
    ax.tick_params(axis='y', labelsize=8, labelcolor='#888888')
    ax.spines[:].set_color('#333355')
    ax.yaxis.set_visible(False)
    ax.set_ylim(0, max(values) * 1.18 if values else 1)
    now_str = datetime.now().strftime("%Y-%m-%d  %H:%M")
    fig.text(
        0.5,
        0.02,
        f"Last Updated: {now_str}",
        ha='center',
        fontsize=11,          # Increased from 7
        fontweight='bold',    # Make it bold
        color=NEON_GOLD       # Or any color you prefer
    )
    fig.tight_layout(rect=[0, 0.03, 1, 1])

    canvas = FigureCanvasTkAgg(fig, master=parent_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
    return canvas

# ══════════════════════════════════════════════════════════
#  PIE CHART
# ══════════════════════════════════════════════════════════
def Draw_PieChart():
    values = []
    labels = []
    colors = [NEON_GOLD, "#4169E1", "#9B59B6", "#1ABC9C", NEON_GREEN]
    for coin_id in cryptosList:
        hdata = gCryptosHDatas.get(coin_id, {})
        price_list = hdata.get("prices", [])
        if price_list:
            values.append(price_list[-1])
            labels.append(coin_id.upper())

    if not values:
        return

    PieChart_CWnd = CreateChildWND(root, "Market Overview – Pie Chart", 800, 560)
    PieChart_CWnd.title("₿ ⟨ MARKET DISTRIBUTION ⟩")

    fig, ax = plt.subplots(figsize=(8, 5), dpi=95)
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_DARK)

    explode = [0.08] * len(values)

    def pct_fmt(pct):
        return f"{pct:.1f}%" if pct >= 1 else ""
    
    wedges, texts, autotexts = ax.pie(
        values,
        labels=None,
        autopct=pct_fmt,
        startangle=120,
        explode=explode,
        shadow=True,
        pctdistance=0.82,
        colors=colors[:len(values)],
        wedgeprops={
            "edgecolor": "#111111",
            "linewidth": 2
        },
    )
    for at in autotexts:
        at.set_fontsize(11)
        at.set_fontweight("bold")
        at.set_color("white")
    ax.legend(wedges, labels, title="Coins", loc="center left",
              bbox_to_anchor=(1, 0, 0.5, 1), fontsize=10,
              title_fontsize=11, facecolor=BG_CARD, edgecolor=ACCENT,
              labelcolor="white")
    ax.set_title("Cryptocurrency Price Distribution", color=NEON_GOLD,
                 fontsize=14, fontweight='bold', pad=20)

    canvas = FigureCanvasTkAgg(fig, master=PieChart_CWnd)
    canvas.draw()
    canvas.get_tk_widget().pack(pady=10, padx=10, fill="both", expand=True)

# ══════════════════════════════════════════════════════════
#  PDF EXPORT  (canvas postscript → ps2pdf)
# ══════════════════════════════════════════════════════════
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "Outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def export_figure_pdf(fig, filename):
    pdf_path = os.path.join(OUTPUT_DIR, filename)
    ps_path  = os.path.join(OUTPUT_DIR, "tmp.ps")
    try:
        fig.savefig(ps_path, format='ps')
        subprocess.Popen(["ps2pdf", ps_path, pdf_path], shell=True).wait()
        os.remove(ps_path)
        print(f"PDF saved → {pdf_path}")
    except Exception as e:
        print(f"PDF export error: {e}")

# ══════════════════════════════════════════════════════════
#  GENERIC COIN DETAIL WINDOW
# ══════════════════════════════════════════════════════════
_coin_windows = {}   # {coin_id: CTkToplevel | None}
_coin_figs    = {}   # {coin_id: Figure}

def open_coin_window(coin_id):
    global _coin_windows, _coin_figs

    label, color = CRYPTO_LABELS.get(coin_id, (coin_id.upper(), NEON_BLUE))

    def build_window():
        # Close old window if exists
        old = _coin_windows.get(coin_id)
        if old:
            try:
                old.destroy()
            except Exception:
                pass
        win = CreateChildWND(root, f"{label} – ⟨ DETAILED STATS ⟩", 530, 560)
        _coin_windows[coin_id] = win

        style_child_header(win, coin_id, color, label)

        # ── top info strip ────────────────────────────────
        info_frame = customtkinter.CTkFrame(win, fg_color=BG_PANEL, corner_radius=8)
        info_frame.pack(fill="x", padx=10, pady=(6, 2))

        snapshot = fetch_current_prices().get(coin_id, {})
        price    = snapshot.get("price_usd", 0)
        chg      = snapshot.get("change_24h", 0)
        chg_col  = NEON_GREEN if chg >= 0 else "#FF4444"
        chg_sym  = "▲" if chg >= 0 else "▼"

        customtkinter.CTkLabel(
            info_frame,
            text=f"  {format_price(price)}",
            font=cFontVal, text_color=color
        ).pack(side="left", padx=10, pady=8)

        customtkinter.CTkLabel(
            info_frame,
            text=f"{chg_sym} {abs(chg):.2f}% (24h)",
            font=cFont, text_color=chg_col
        ).pack(side="left", padx=6)

        # ── chart area ────────────────────────────────────
        chart_frame = customtkinter.CTkFrame(win, fg_color=BG_CARD, corner_radius=10)
        chart_frame.pack(fill="both", expand=True, padx=10, pady=6)

        hdata = gCryptosHDatas.get(coin_id, {})
        price_list = hdata.get("prices", [])
        mc_list    = hdata.get("market_caps", [0])
        vol_list   = hdata.get("total_volumes", [0])

        latest_price = price_list[-1] if price_list else price
        mc_val  = mc_list[-1]  if mc_list  else snapshot.get("market_cap", 0)
        vol_val = vol_list[-1] if vol_list else snapshot.get("volume_24h", 0)

        price_label = "Price (₹)" if gCurrencyMode == "INR" else "Price ($)"
        price_value = (
            latest_price * USD_TO_INR
            if gCurrencyMode == "INR"
            else latest_price
        )
        
        bar_data = {
            price_label:    price_value,
            "Mkt Cap\n(M)": mc_val / 1e6,
            "Vol 24h\n(M)": vol_val / 1e6,
        }
        canvas = Draw_ModernBarChart(chart_frame, bar_data, label, color)
        _coin_figs[coin_id] = canvas

        # ── action buttons ────────────────────────────────
        btn_frame = customtkinter.CTkFrame(win, fg_color=BG_DARK, corner_radius=0)
        btn_frame.pack(fill="x", padx=10, pady=(2, 8))

        def do_refresh():
            fresh = FetchHistoricalDataByName(coin_id)
            if fresh:
                gCryptosHDatas[coin_id] = fresh[coin_id]
                COIN_VARS[coin_id].set(format_price(price_list[-1]))
            build_window()

        def do_pdf():
            f = _coin_figs.get(coin_id)
            if f:
                export_figure_pdf(f, f"{label}_Output.pdf")

        customtkinter.CTkButton(
            btn_frame, text="⟳  Refresh", command=do_refresh,
            fg_color=ACCENT, hover_color="#1e4080",
            text_color=NEON_BLUE, font=cFont, width=110, height=34, corner_radius=8
        ).pack(side="left", padx=(0, 8))

        customtkinter.CTkButton(
            btn_frame, text="⬇  Export PDF", command=do_pdf,
            fg_color="#2d1b00", hover_color="#4a2e00",
            text_color=NEON_GOLD, font=cFont, width=130, height=34, corner_radius=8
        ).pack(side="left")

    t = Thread(target=lambda: root.after(0, build_window), daemon=True)
    t.start()

# Specific wrappers (keeps original function names intact)
def DisplayBTC_WND():  open_coin_window("bitcoin")
def DisplayADA_WND():  open_coin_window("cardano")
def DisplayETH_WND():  open_coin_window("ethereum")
def DisplayXRP_WND():  open_coin_window("ripple")
def DisplaySOLA_WND(): open_coin_window("solana")

# ══════════════════════════════════════════════════════════
#  DEVELOPERS WINDOW
# ══════════════════════════════════════════════════════════
_dev_win = None

def DisplayDEVS():
    global _dev_win
    try:
        if _dev_win and _dev_win.winfo_exists():
            _dev_win.lift()
            return
    except Exception:
        pass

    _dev_win = CreateChildWND(root, "Developers", 440, 300)
    _dev_win.title("₿ ⟨ DEVELOPERS ⟩")

    customtkinter.CTkLabel(
        _dev_win, text="⟨ CryptoTracker ⟩",
        font=CTkFont(family='Consolas', size=20, weight='bold'),
        text_color=NEON_GOLD
    ).pack(pady=(24, 4))

    customtkinter.CTkLabel(
        _dev_win, text="Developed by:",
        font=cFont, text_color="#FFFFFF"
    ).pack()

    for name in ["★  GURU CHANDRA M V",
                 "★  BALAJI G"]:
        customtkinter.CTkLabel(
            _dev_win, text=name,
            font=cFont, text_color=NEON_GREEN
        ).pack(pady=3)

    customtkinter.CTkLabel(
        _dev_win,
        text="API: Binance API (api.binance.com)",
        font=cFontTitle, text_color="#CF9FFF"
    ).pack(pady=(12, 0))

# ══════════════════════════════════════════════════════════
#  MAIN GUI LAYOUT
# ══════════════════════════════════════════════════════════
CRYPTO_IMAGES = {}

for coin_id, (symbol, _) in CRYPTO_LABELS.items():
    filename = f"{symbol.lower()}.png"

    CRYPTO_IMAGES[coin_id] = load_image(
        filename,
        size=(50, 50)
    )
def DisplayGUI():
    # ── top bar ───────────────────────────────────────────
    topbar = customtkinter.CTkFrame(root, fg_color=BG_PANEL,
                                    corner_radius=0, height=46)
    topbar.pack(fill="x", side="top")
    topbar.pack_propagate(False)

    customtkinter.CTkLabel(
        topbar, text="₿       CRYPTO  TRACKER",
        font=cFontTitle, text_color=NEON_GOLD
    ).pack(side="left", padx=12, pady=10)

    global gCurrencyBtn
    initial_img = gUSD_Image if gCurrencyMode == "INR" else gINR_Image
    gCurrencyBtn = customtkinter.CTkButton(
        topbar,
        text="",
        image=initial_img,
        command=ToggleAppearance,
        fg_color="transparent",
        hover_color=ACCENT,
        width=36,
        height=36,
        corner_radius=6
    )
    gCurrencyBtn.pack(side="right", padx=8, pady=5)

    # ── scrollable coin list ───────────────────────────────
    scroll_frame = customtkinter.CTkScrollableFrame(
        root, fg_color=BG_DARK, corner_radius=0
    )
    scroll_frame.pack(fill="both", expand=True)

    for coin_id in cryptosList:
        img = CRYPTO_IMAGES[coin_id]
        symbol, _ = CRYPTO_LABELS[coin_id]
        cmd = lambda c=coin_id: open_coin_window(c)
        tip = f"{coin_id.capitalize()} [{symbol}]"
        _, accent_col = CRYPTO_LABELS[coin_id]
        sym, _        = CRYPTO_LABELS[coin_id]

        card = customtkinter.CTkFrame(
            scroll_frame, fg_color=BG_CARD,
            corner_radius=12, border_width=1, border_color=ACCENT
        )
        card.pack(fill="x", padx=10, pady=5)

        # coin image button
        btn = customtkinter.CTkButton(
            card, text="", image=img, command=cmd,
            fg_color="transparent", hover_color=ACCENT,
            width=56, height=56, corner_radius=10
        )
        btn.pack(side="left", padx=(8, 4), pady=8)
        ToolTip(btn, msg=tip, delay=0.3, follow=True, font=cFontTitle,
                parent_kwargs={"bg": "#111", "padx": 2, "pady": 2},
                fg="white", bg="#333", padx=8, pady=6)

        # labels: name + price
        info = customtkinter.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=8)

        customtkinter.CTkLabel(
            info, text=coin_id.capitalize(),
            font=cFont, text_color="#cccccc", anchor="w"
        ).pack(anchor="w")

        price_row = customtkinter.CTkFrame(info, fg_color="transparent")
        price_row.pack(anchor="w")

        customtkinter.CTkLabel(
            price_row,
            textvariable=COIN_VARS[coin_id],
            font=cFontVal, text_color=accent_col
        ).pack(side="left")

        # open button
        customtkinter.CTkButton(
            card, text="→", command=cmd,
            fg_color=ACCENT, hover_color="#1e4080",
            text_color=NEON_BLUE, font=cFontTitle,
            width=38, height=38, corner_radius=8
        ).pack(side="right", padx=10, pady=10)

    # ── bottom bar ────────────────────────────────────────
    bottombar = customtkinter.CTkFrame(root, fg_color=BG_PANEL,
                                       corner_radius=0, height=40)
    bottombar.pack(fill="x", side="bottom")
    bottombar.pack_propagate(False)

    customtkinter.CTkButton(
        bottombar, text="📊 PIE-CHART", command=Draw_PieChart,
        fg_color="transparent", hover_color=ACCENT,
        text_color=NEON_GOLD, font=cFontTitle,
        width=90, height=32, corner_radius=6
    ).pack(side="left", padx=8, pady=4)

    customtkinter.CTkButton(
        bottombar,
        text=" DEVS",
        image=gDEV_Image,
        compound="left",      # image on left of text
        command=DisplayDEVS,
        fg_color="transparent",
        hover_color=ACCENT,
        text_color="#aaaaaa",
        font=cFontTitle,
        width=90,
        height=32,
        corner_radius=6
    ).pack(side="right", padx=8, pady=4)

# ══════════════════════════════════════════════════════════
#  APPLICATION ENTRY
# ══════════════════════════════════════════════════════════
def start_gui():
    if gbInitializeDB:
        root.after(600, start_gui)
        return
    DisplayGUI()
    # Draw_PieChart()
    RefreshCurrencyDisplay()

CreateDatabase()
FetchPricesThread()
root.after(600, start_gui)
root.mainloop()