# M-AI — MILITARY-AI
# Edukacyjny panel publicznych danych o państwach.
# Uruchom lokalnie: python app.py

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, urlencode, parse_qs
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import json
import os
import csv
import io
import time
import sqlite3
import hashlib
import secrets
import hmac
import re
import ipaddress
import xml.etree.ElementTree as ET
from http.cookies import SimpleCookie
from concurrent.futures import ThreadPoolExecutor

COUNTRY_NAMES_PL = {
    "PL": "Polska", "US": "Stany Zjednoczone", "GB": "Wielka Brytania",
    "FR": "Francja", "DE": "Niemcy", "JP": "Japonia", "CA": "Kanada",
    "AU": "Australia", "IT": "Włochy", "ES": "Hiszpania", "BR": "Brazylia",
    "IN": "Indie", "KR": "Korea Południowa", "TR": "Turcja", "NO": "Norwegia",
    "SE": "Szwecja", "UA": "Ukraina", "RU": "Rosja", "CN": "Chiny",
    "AR": "Argentyna", "MX": "Meksyk", "NL": "Niderlandy", "BE": "Belgia",
    "CH": "Szwajcaria", "AT": "Austria", "CZ": "Czechy", "SK": "Słowacja",
    "HU": "Węgry", "RO": "Rumunia", "BG": "Bułgaria", "GR": "Grecja",
    "PT": "Portugalia", "FI": "Finlandia", "DK": "Dania", "IE": "Irlandia",
    "IS": "Islandia", "IL": "Izrael", "SA": "Arabia Saudyjska", "EG": "Egipt",
    "ZA": "Republika Południowej Afryki", "NZ": "Nowa Zelandia"
}

INDICATORS = {
    # Dane ogólne i obronne — tylko zagregowane wskaźniki publiczne.
    "population": "SP.POP.TOTL",
    "gdp": "NY.GDP.MKTP.CD",
    "defense_share": "MS.MIL.XPND.GD.ZS",
    "military_expenditure": "MS.MIL.XPND.CD",
    "personnel": "MS.MIL.TOTL.P1",
    "land_area": "AG.LND.TOTL.K2",
    # Gospodarka — World Development Indicators.
    "gdp_growth": "NY.GDP.MKTP.KD.ZG",
    "gdp_per_capita": "NY.GDP.PCAP.CD",
    "inflation": "FP.CPI.TOTL.ZG",
    "unemployment": "SL.UEM.TOTL.ZS",
    "exports": "NE.EXP.GNFS.CD",
    "imports": "NE.IMP.GNFS.CD",
    "exports_pct": "NE.EXP.GNFS.ZS",
    "imports_pct": "NE.IMP.GNFS.ZS",
    "fdi": "BX.KLT.DINV.CD.WD",
    "government_debt": "GC.DOD.TOTL.GD.ZS",
    "agriculture": "NV.AGR.TOTL.ZS",
    "industry": "NV.IND.TOTL.ZS",
    "services": "NV.SRV.TOTL.ZS",
    "exchange_rate": "PA.NUS.FCRF",
    "reserves": "FI.RES.TOTL.CD",
    "population_growth": "SP.POP.GROW",
    "urban_population": "SP.URB.TOTL.IN.ZS",
}

ECONOMY_LABELS = {
    "gdp_growth": ("Wzrost PKB", "% rocznie", "percent"),
    "gdp_per_capita": ("PKB na mieszkańca", "USD na osobę", "money"),
    "inflation": ("Inflacja CPI", "% rocznie", "percent"),
    "unemployment": ("Bezrobocie", "% siły roboczej", "percent"),
    "exports": ("Eksport towarów i usług", "USD", "money"),
    "imports": ("Import towarów i usług", "USD", "money"),
    "exports_pct": ("Eksport względem PKB", "% PKB", "percent"),
    "imports_pct": ("Import względem PKB", "% PKB", "percent"),
    "fdi": ("Bezpośrednie inwestycje zagraniczne", "USD", "money"),
    "government_debt": ("Dług publiczny", "% PKB", "percent"),
    "agriculture": ("Rolnictwo — udział w PKB", "% PKB", "percent"),
    "industry": ("Przemysł — udział w PKB", "% PKB", "percent"),
    "services": ("Usługi — udział w PKB", "% PKB", "percent"),
    "exchange_rate": ("Kurs walutowy", "jednostek waluty za 1 USD", "number"),
    "reserves": ("Rezerwy międzynarodowe", "USD", "money"),
    "population_growth": ("Przyrost ludności", "% rocznie", "percent"),
    "urban_population": ("Ludność miejska", "% ludności", "percent"),
}


COUNTRY_LIST_CACHE = None
COUNTRY_LIST_CACHE_AT = 0
COUNTRY_DATA_CACHE = {}


def fetch_json(url, timeout=12):
    request = Request(url, headers={
        "User-Agent": "M-AI educational public-data app/1.0",
        "Accept": "application/json,text/plain,*/*",
    })
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_countries():
    """Pobiera państwa i gospodarki z World Bank, bez wierszy zbiorczych."""
    global COUNTRY_LIST_CACHE, COUNTRY_LIST_CACHE_AT
    if COUNTRY_LIST_CACHE is not None and time.time() - COUNTRY_LIST_CACHE_AT < 3600:
        return COUNTRY_LIST_CACHE

    url = "https://api.worldbank.org/v2/country?" + urlencode({"format": "json", "per_page": 400})
    try:
        payload = fetch_json(url)
        rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []
        countries = []
        for item in rows:
            code = item.get("iso2Code", "")
            region = (item.get("region") or {}).get("value", "")
            if len(code) == 2 and region != "Aggregates":
                countries.append({
                    "code": code,
                    "iso3": item.get("id", ""),
                    "name": COUNTRY_NAMES_PL.get(code, item.get("name", code)),
                    "capital": item.get("capitalCity") or "Brak danych",
                    "region": region or "Brak danych",
                    "income_level": (item.get("incomeLevel") or {}).get("value", "Brak danych"),
                })
        if countries:
            COUNTRY_LIST_CACHE = sorted(countries, key=lambda row: row["name"].casefold())
            COUNTRY_LIST_CACHE_AT = time.time()
            return COUNTRY_LIST_CACHE
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError):
        pass

    # Nie pokazujemy krótkiej, niepełnej listy jako „wszystkich państw”.
    return []


def latest_value(country_code, indicator):
    """Zwraca najnowszą niepustą obserwację z API World Bank."""
    base = f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator}?"
    attempts = [
        base + urlencode({"format": "json", "mrnev": 1, "per_page": 5}),
        base + urlencode({"format": "json", "per_page": 1000}),
    ]
    for url in attempts:
        try:
            payload = fetch_json(url, timeout=12)
            rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []
            available = [row for row in rows if row.get("value") is not None]
            if available:
                row = max(available, key=lambda item: int(item.get("date") or 0))
                return {"value": row["value"], "year": row.get("date", ""), "source": "World Bank"}
        except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError):
            continue
    return None


def owid_latest(slug, iso3, metric_hint):
    """Pobiera ostatnią obserwację z otwartego CSV Our World in Data."""
    cached = OWID_DATA_CACHE.get(slug)
    if cached and time.time() - cached[0] < 12 * 3600:
        return cached[1].get(iso3)

    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=false"
    request = Request(url, headers={
        "User-Agent": "M-AI educational public-data app/1.0",
        "Accept": "text/csv,text/plain,*/*",
    })
    with urlopen(request, timeout=20) as response:
        content = response.read().decode("utf-8-sig", errors="replace")

    reader = csv.DictReader(io.StringIO(content))
    fields = reader.fieldnames or []
    code_field = next((f for f in fields if f.casefold() == "code"), None)
    year_field = next((f for f in fields if f.casefold() == "year"), None)
    if not code_field or not year_field:
        raise ValueError(f"Nieoczekiwany format danych OWID: {slug}")

    hints = [h.casefold() for h in metric_hint]
    value_field = next((f for f in fields if all(h in f.casefold() for h in hints)), None)
    if not value_field:
        candidates = [f for f in fields if f not in ("Entity", code_field, year_field)]
        value_field = candidates[0] if len(candidates) == 1 else None
    if not value_field:
        raise ValueError(f"Nie znaleziono kolumny wartości w danych OWID: {slug}")

    latest = {}
    for row in reader:
        code = (row.get(code_field) or "").upper()
        if not code:
            continue
        try:
            year = int(float(row.get(year_field) or ""))
            value = float(row.get(value_field) or "")
        except (ValueError, TypeError):
            continue
        old = latest.get(code)
        if old is None or year > int(old["year"]):
            latest[code] = {"value": value, "year": str(year), "source": "Our World in Data"}
    OWID_DATA_CACHE[slug] = (time.time(), latest)
    return latest.get(iso3)



def country_data(code):
    code = code.upper()
    cached = COUNTRY_DATA_CACHE.get(code)
    if cached and time.time() - cached[0] < 900:
        return cached[1]

    country = next((item for item in get_countries() if item["code"] == code), None)
    if country is None:
        return None

    # Wskaźniki pobieramy równolegle. Poprzednia wersja odpytując API
    # sekwencyjnie potrafiła długo czekać i kończyć się pustym ekranem.
    with ThreadPoolExecutor(max_workers=10) as pool:
        pairs = list(pool.map(lambda pair: (pair[0], latest_value(code, pair[1])), INDICATORS.items()))
    raw = dict(pairs)

    # Wydatki: World Bank/SIPRI, a gdy API WB nie odpowie — otwarty eksport OWID/SIPRI.
    spending_source = "World Bank / SIPRI"
    if not raw.get("military_expenditure") and country.get("iso3"):
        try:
            fallback = owid_latest("military-spending-sipri", country["iso3"], ("military expenditure", "current us"))
            if fallback:
                raw["military_expenditure"] = fallback
                spending_source = "Our World in Data / SIPRI"
        except Exception:
            pass

    # Udział wydatków w PKB: niezależna seria SIPRI/OWID jako awaryjne źródło.
    defense_share_source = "World Bank / SIPRI"
    if not raw.get("defense_share") and country.get("iso3"):
        try:
            fallback = owid_latest("military-spending-as-a-share-of-gdp-sipri", country["iso3"], ("gdp",))
            if fallback:
                raw["defense_share"] = fallback
                defense_share_source = "Our World in Data / SIPRI"
        except Exception:
            pass

    # Porównujemy dwie jawnie opisane serie personelu. Wybieramy nowszy rok,
    # ale w odpowiedzi zapisujemy, z którego zbioru pochodzi liczba.
    personnel_source = "World Bank / IISS"
    if country.get("iso3"):
        try:
            fallback = owid_latest("military-personnel", country["iso3"], ("military personnel",))
            current = raw.get("personnel")
            if fallback and (not current or int(fallback["year"]) > int(current["year"])):
                raw["personnel"] = fallback
                personnel_source = "Our World in Data / Correlates of War"
        except Exception:
            pass

    population = raw["population"]["value"] if raw.get("population") else None
    personnel = raw["personnel"]["value"] if raw.get("personnel") else None
    same_year = bool(raw.get("population") and raw.get("personnel") and raw["population"].get("year") == raw["personnel"].get("year"))
    personnel_per_1000 = personnel / population * 1000 if personnel is not None and population and same_year else None
    exports = raw["exports"]["value"] if raw.get("exports") else None
    imports = raw["imports"]["value"] if raw.get("imports") else None
    trade_balance = exports - imports if exports is not None and imports is not None else None

    result = {
        "code": code,
        "iso3": country.get("iso3", ""),
        "name": country["name"],
        "capital": country["capital"],
        "region": country["region"],
        "income_level": country["income_level"],
        "indicators": raw,
        "indicator_codes": INDICATORS,
        "population": raw.get("population"),
        "gdp": raw.get("gdp"),
        "defense_share": raw.get("defense_share"),
        "military_expenditure": raw.get("military_expenditure"),
        "personnel": raw.get("personnel"),
        "personnel_source": personnel_source,
        "military_expenditure_source": spending_source,
        "defense_share_source": defense_share_source,
        "land_area": raw.get("land_area"),
        "personnel_per_1000": personnel_per_1000,
        "reported_spending": raw.get("military_expenditure")["value"] if raw.get("military_expenditure") else None,
        "trade_balance": trade_balance,
        "source": "World Bank — World Development Indicators",
        "source_url": "https://data.worldbank.org/",
    }
    COUNTRY_DATA_CACHE[code] = (time.time(), result)
    return result


# --- Konta, sesje i historia (SQLite) ---
DB_PATH = os.environ.get("MAI_DB_PATH", "mai.sqlite3")
SESSION_DAYS = 30
# Bezpłatne źródła publiczne; nie wymagają kluczy API.
SEC_TICKERS_CACHE = None
SEC_TICKERS_CACHE_AT = 0
STOCK_SEARCH_CACHE = {}
STOCK_CHART_CACHE = {}
WEB_SEARCH_CACHE = {}
OWID_DATA_CACHE = {}


def db_connect():
    folder = os.path.dirname(os.path.abspath(DB_PATH))
    os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY COLLATE NOCASE,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            expires_at INTEGER NOT NULL,
            FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            category TEXT NOT NULL,
            query TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_history_user ON search_history(username, id DESC);
        """)


def password_digest(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 310000).hex()


def create_session(handler, username):
    token = secrets.token_urlsafe(36)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires = int(time.time()) + SESSION_DAYS * 86400
    with db_connect() as conn:
        conn.execute("INSERT INTO sessions(token_hash, username, expires_at) VALUES(?,?,?)", (token_hash, username, expires))
    secure = "; Secure" if handler.headers.get("X-Forwarded-Proto", "").lower() == "https" else ""
    handler.response_cookie = f"mai_session={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age={SESSION_DAYS*86400}{secure}"


def current_user(handler):
    cookie = SimpleCookie()
    try:
        cookie.load(handler.headers.get("Cookie", ""))
        morsel = cookie.get("mai_session")
        if not morsel:
            return None
        token_hash = hashlib.sha256(morsel.value.encode("utf-8")).hexdigest()
        with db_connect() as conn:
            row = conn.execute("SELECT username FROM sessions WHERE token_hash=? AND expires_at>?", (token_hash, int(time.time()))).fetchone()
            return row["username"] if row else None
    except (sqlite3.Error, ValueError):
        return None


def require_user(handler):
    user = current_user(handler)
    if not user:
        json_response(handler, {"error": "Zaloguj się, aby korzystać z tej funkcji."}, 401)
        return None
    return user


def save_history(username, category, query):
    query = str(query).strip()[:300]
    if not query:
        return
    with db_connect() as conn:
        conn.execute("INSERT INTO search_history(username, category, query, created_at) VALUES(?,?,?,?)",
                     (username, category[:30], query, int(time.time())))
        conn.execute("DELETE FROM search_history WHERE username=? AND id NOT IN (SELECT id FROM search_history WHERE username=? ORDER BY id DESC LIMIT 100)", (username, username))


def get_sec_tickers():
    """Publiczny katalog spółek z SEC (głównie rynek USA), bez klucza API."""
    global SEC_TICKERS_CACHE, SEC_TICKERS_CACHE_AT
    if SEC_TICKERS_CACHE is not None and time.time() - SEC_TICKERS_CACHE_AT < 86400:
        return SEC_TICKERS_CACHE
    url = "https://www.sec.gov/files/company_tickers_exchange.json"
    request = Request(url, headers={"User-Agent": "M-AI educational project contact: public-data@example.com", "Accept": "application/json"})
    payload = fetch_json_request(request, timeout=25)
    fields = payload.get("fields", [])
    rows = payload.get("data", [])
    records = []
    for row in rows:
        item = dict(zip(fields, row))
        ticker = str(item.get("ticker") or "").strip().upper()
        name = str(item.get("name") or "").strip()
        if ticker and name:
            records.append({"symbol": ticker, "name": name, "exchange": item.get("exchange") or "USA", "country": "USA", "stooq_symbol": ticker.lower().replace(".", "-") + ".us"})
    SEC_TICKERS_CACHE = records
    SEC_TICKERS_CACHE_AT = time.time()
    return records


def stock_search(query):
    query = query.strip()[:80]
    if len(query) < 2:
        return []
    key = query.casefold()
    cached = STOCK_SEARCH_CACHE.get(key)
    if cached and time.time() - cached[0] < 3600:
        return cached[1]
    records = get_sec_tickers()
    exact = [r for r in records if r["symbol"].casefold() == key]
    matches = exact + [r for r in records if key in r["name"].casefold() and r not in exact]
    if not exact:
        matches += [r for r in records if key in r["symbol"].casefold() and r not in matches]
    results = [{k: r[k] for k in ("symbol", "name", "exchange", "country", "stooq_symbol")} for r in matches[:15]]
    STOCK_SEARCH_CACHE[key] = (time.time(), results)
    return results


def stock_history(symbol):
    """Historia dzienna. Próbuje Stooq, a następnie publiczny wykres Yahoo Finance.
    Dane są historyczne/opóźnione, nie są gwarantowanymi notowaniami na żywo.
    """
    symbol = symbol.strip()[:40]
    cache_key = symbol.casefold()
    cached = STOCK_CHART_CACHE.get(cache_key)
    if cached and time.time() - cached[0] < 1800:
        return cached[1]

    errors = []
    # Źródło 1: Stooq (CSV)
    stooq_symbol = symbol.lower()
    if not stooq_symbol.endswith((".us", ".uk", ".de", ".pl")):
        stooq_symbol = stooq_symbol.replace(".", "-") + ".us"
    try:
        url = "https://stooq.com/q/d/l/?" + urlencode({"s": stooq_symbol, "i": "d"})
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 M-AI educational project", "Accept": "text/csv,*/*"})
        with urlopen(request, timeout=15) as response:
            raw = response.read().decode("utf-8", errors="replace")
        lines = raw.strip().splitlines()
        history = []
        if len(lines) > 1 and lines[0].lower().startswith("date,"):
            for line in lines[1:]:
                parts = line.split(",")
                if len(parts) >= 5:
                    try:
                        history.append({"date": parts[0], "close": float(parts[4]), "volume": int(float(parts[5])) if len(parts)>5 and parts[5] else None, "currency": "USD"})
                    except (ValueError, TypeError):
                        continue
        if history:
            result = {"symbol": symbol.upper(), "history": history[-180:], "source": "Stooq",
                      "last_updated": history[-1]["date"],
                      "note": "Historyczne notowania dzienne ze Stooq. Nie są to dane na żywo; dostępność zależy od symbolu i rynku."}
            STOCK_CHART_CACHE[cache_key] = (time.time(), result)
            return result
        errors.append("Stooq nie zwrócił serii dla tego symbolu")
    except Exception as exc:
        errors.append("Stooq: " + str(exc)[:180])

    # Źródło 2: Yahoo Finance chart endpoint (bez klucza; endpoint nieoficjalny i może ograniczać ruch).
    yahoo_symbol = symbol.upper().replace(".", "-")
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        try:
            url = f"https://{host}/v8/finance/chart/{yahoo_symbol}?" + urlencode({"range": "1y", "interval": "1d"})
            request = Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36", "Accept": "application/json"})
            payload = fetch_json_request(request, timeout=18)
            chart = (payload.get("chart") or {})
            if chart.get("error"):
                raise RuntimeError(str(chart["error"].get("description") or "Błąd dostawcy danych"))
            item = (chart.get("result") or [None])[0]
            if not item:
                raise RuntimeError("Brak historii dla symbolu")
            timestamps = item.get("timestamp") or []
            quotes = (((item.get("indicators") or {}).get("quote") or [{}])[0])
            closes = quotes.get("close") or []
            history = []
            for stamp, close in zip(timestamps, closes):
                if close is None:
                    continue
                history.append({"date": time.strftime("%Y-%m-%d", time.gmtime(stamp)), "close": float(close), "volume": None, "currency": (item.get("meta") or {}).get("currency", "")})
            if not history:
                raise RuntimeError("Dostawca nie zwrócił notowań zamknięcia")
            result = {"symbol": symbol.upper(), "history": history[-180:], "source": "Yahoo Finance",
                      "last_updated": history[-1]["date"],
                      "note": "Historyczne notowania dzienne z Yahoo Finance. Źródło może ograniczać automatyczne zapytania; dane nie są gwarantowane jako czasu rzeczywistego."}
            STOCK_CHART_CACHE[cache_key] = (time.time(), result)
            return result
        except Exception as exc:
            errors.append(host + ": " + str(exc)[:180])

    raise RuntimeError("Nie udało się pobrać historii tej spółki. " + " | ".join(errors))


def is_restricted_search(query):
    """Block searches that seek weapon access/use or practical violent instructions."""
    q = query.casefold()
    blocked_groups = [
        ("weapon", "firearm", "gun", "rifle", "pistol", "ammunition", "ammo", "buy a gun", "how to use a gun"),
        ("broń", "pistolet", "karabin", "amunicja", "nabój", "kupno broni", "jak używać broni", "jak zrobić broń"),
        ("build a weapon", "make a bomb", "explosive", "attack plan", "attack tactics", "how to attack", "weapon instructions"),
        ("ładunek wybuchowy", "materiały wybuchowe", "plan ataku", "taktyka ataku", "instrukcja obsługi broni"),
    ]
    return any(term in q for group in blocked_groups for term in group)

class SearchHTMLParser(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    def __init__(self):
        super().__init__(); self.results=[]; self.current=None; self.capture=None
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag == "a" and ("result__a" in attrs.get("class", "") or "result-link" in attrs.get("class", "")):
            self.current={"title":"", "url":attrs.get("href", ""), "snippet":""}; self.capture="title"
        elif self.current and tag in ("a", "div", "td") and ("result__snippet" in attrs.get("class", "") or "result-snippet" in attrs.get("class", "")):
            self.capture="snippet"
    def handle_data(self, data):
        if self.current and self.capture:
            self.current[self.capture] += data
    def handle_endtag(self, tag):
        if self.current and tag == "a" and self.capture == "title":
            if self.current["url"].startswith("http"):
                self.results.append(self.current)
            self.current=None; self.capture=None
        elif self.current and self.capture == "snippet" and tag in ("div", "td"):
            self.capture=None


def _normalise_search_url(url):
    url = (url or "").strip()
    if url.startswith("//"):
        url = "https:" + url
    parsed = urlparse(url)
    if "duckduckgo.com" in (parsed.netloc or ""):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        if target.startswith("http"):
            return target
    return url


class ArticleContentParser(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    """Wyciąga główny tekst i metadane z HTML bez zewnętrznych bibliotek."""
    BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "blockquote"}
    SKIP_TAGS = {"script", "style", "svg", "nav", "footer", "header", "aside", "form", "noscript", "iframe"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts = []
        self.parts = []
        self.meta = {}
        self.skip_stack = []
        self.block_stack = []
        self.current = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.SKIP_TAGS:
            self.skip_stack.append(tag)
            return
        if self.skip_stack:
            return
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").casefold()
            value = (attrs.get("content") or "").strip()
            if key and value:
                self.meta[key] = value
        if tag in self.BLOCK_TAGS:
            if self.current:
                self._flush()
            self.block_stack.append(tag)

    def handle_endtag(self, tag):
        if self.skip_stack:
            if tag in self.skip_stack:
                reverse_index = self.skip_stack[::-1].index(tag)
                del self.skip_stack[len(self.skip_stack) - reverse_index - 1:]
            return
        if tag == "title":
            self.in_title = False
        if tag in self.block_stack:
            self._flush()
            reverse_index = self.block_stack[::-1].index(tag)
            del self.block_stack[len(self.block_stack) - reverse_index - 1:]

    def handle_data(self, data):
        if self.skip_stack:
            return
        value = re.sub(r"\s+", " ", data or " ").strip()
        if not value:
            return
        if self.in_title:
            self.title_parts.append(value)
        elif self.block_stack:
            self.current.append(value)

    def _flush(self):
        value = re.sub(r"\s+", " ", " ".join(self.current)).strip()
        if len(value) >= 45:
            self.parts.append(value)
        self.current = []


def _safe_public_http_url(url):
    """Nie pobieraj stron lokalnych ani adresów spoza HTTP/HTTPS."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname.casefold().rstrip(".")
        if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_global:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False


def _bing_rss_results(query):
    """Awaryjny odczyt publicznego kanału RSS Bing."""
    url = "https://www.bing.com/search?" + urlencode({"q": query, "format": "rss"})
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; MAIResearch/1.0)",
        "Accept": "application/rss+xml, application/xml, text/xml",
    })
    with urlopen(request, timeout=6) as response:
        raw = response.read(400_000)
    root = ET.fromstring(raw)
    results = []
    for item in root.findall(".//item")[:8]:
        title = (item.findtext("title") or "").strip()
        link = _normalise_search_url(item.findtext("link") or "")
        snippet = re.sub(r"<[^>]+>", " ", item.findtext("description") or "")
        snippet = re.sub(r"\s+", " ", snippet).strip()
        if title and _safe_public_http_url(link):
            results.append({"title": title, "url": link, "snippet": snippet, "engine": "Bing"})
    return results


def _ddg_results(query, host, path):
    url = f"https://{host}{path}?" + urlencode({"q": query})
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
    })
    with urlopen(request, timeout=6) as response:
        html = response.read(700_000).decode("utf-8", errors="replace")
    parser = SearchHTMLParser()
    parser.feed(html)
    results = parser.results[:8]
    clean = []
    for item in results:
        link = _normalise_search_url(item.get("url"))
        if _safe_public_http_url(link):
            clean.append({"title": re.sub(r"\s+", " ", item.get("title", "")).strip(),
                          "url": link,
                          "snippet": re.sub(r"\s+", " ", item.get("snippet", "")).strip(),
                          "engine": "DuckDuckGo"})
    return clean


def _fetch_article(item):
    """Pobiera ograniczoną ilość treści strony, aby odpowiedź nie opierała się tylko na snippecie."""
    url = item.get("url", "")
    if not _safe_public_http_url(url):
        return item
    try:
        request = Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; M-AI-Research/1.0)",
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
        })
        with urlopen(request, timeout=6) as response:
            content_type = response.headers.get("Content-Type", "").casefold()
            if content_type and not ("html" in content_type or "xhtml" in content_type):
                return item
            raw = response.read(650_000)
            charset = response.headers.get_content_charset() or "utf-8"
        html = raw.decode(charset, errors="replace")
        parser = ArticleContentParser()
        parser.feed(html)
        parser._flush()
        page_title = " ".join(parser.title_parts).strip()
        if page_title:
            item["page_title"] = page_title[:240]
        item["content"] = "\n".join(parser.parts)[:14_000]
        item["description"] = (parser.meta.get("description") or parser.meta.get("og:description") or
                               parser.meta.get("twitter:description") or "")[:700]
        item["published"] = (parser.meta.get("article:published_time") or parser.meta.get("datepublished") or
                             parser.meta.get("date") or parser.meta.get("pubdate") or "")[:40]
    except Exception as exc:
        item["fetch_error"] = str(exc)[:100]
    return item


def _query_terms(query):
    stop = {
        "jaki", "jaka", "jakie", "jest", "są", "czy", "oraz", "tego", "też", "dla", "przez", "pod", "nad",
        "the", "and", "for", "with", "from", "that", "this", "what", "when", "where", "who", "how", "why",
        "are", "was", "were", "does", "did", "have", "has", "into", "about", "tell", "show", "find",
    }
    return [w for w in re.findall(r"[a-ząćęłńóśźż0-9]{3,}", query.casefold()) if w not in stop]


def _relevant_sentences(query, results):
    terms = _query_terms(query)
    candidates = []
    for index, item in enumerate(results, 1):
        source_text = item.get("content") or item.get("description") or item.get("snippet") or ""
        source_text = re.sub(r"\s+", " ", source_text)
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9])|\s+[•▪]\s+", source_text)
        local = []
        for sentence in sentences:
            sentence = sentence.strip(" \t\r\n•-–")
            if not 55 <= len(sentence) <= 480:
                continue
            words = set(re.findall(r"[a-ząćęłńóśźż0-9]{3,}", sentence.casefold()))
            if terms:
                hits = sum(1 for term in terms if term in words or any(len(term) >= 5 and (word.startswith(term[:5]) or term.startswith(word[:5])) for word in words))
                if hits == 0:
                    continue
                score = hits / min(len(terms), 5)
            else:
                score = 0.1
            local.append((score, sentence, index))
        local.sort(key=lambda x: (x[0], min(len(x[1]), 280)), reverse=True)
        candidates.extend(local[:2])
    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen = []
    used_sources = set()
    for score, sentence, index in candidates:
        if index in used_sources:
            continue
        chosen.append((sentence, index))
        used_sources.add(index)
        if len(chosen) >= 5:
            break
    return chosen


def _compose_researched_answer(query, results):
    evidence = _relevant_sentences(query, results)
    if not evidence:
        snippets = []
        for index, item in enumerate(results, 1):
            text = item.get("snippet") or item.get("description") or ""
            if text and len(text) > 35:
                snippets.append((text[:360], index))
            if len(snippets) >= 3:
                break
        evidence = snippets
    if not evidence:
        return ("Znalazłem strony powiązane z pytaniem, ale nie udało się odczytać wystarczającej treści, ") + \
               ("aby przygotować rzetelną odpowiedź. Otwórz źródła poniżej lub spróbuj sformułować pytanie dokładniej.")

    lines = ["Odpowiedź M-AI na podstawie odczytanych źródeł:"]
    for sentence, index in evidence:
        lines.append(f"• {sentence} [{index}]")
    distinct_domains = {urlparse(item.get("url", "")).netloc.casefold().removeprefix("www.") for item in results}
    if len(distinct_domains) >= 2 and len(evidence) >= 2:
        lines.append("\nInformacje zestawiono z kilku niezależnych stron. Sprawdź daty publikacji i kontekst w źródłach.")
    else:
        lines.append("\nUwaga: znaleziono ograniczoną liczbę niezależnych źródeł; traktuj odpowiedź jako wstępne podsumowanie.")
    lines.append("Numery w nawiasach kwadratowych odpowiadają linkom poniżej. Jeśli źródła nie podają odpowiedzi wprost, M-AI nie dopowiada brakujących faktów.")
    return "\n".join(lines)


def brave_context(query):
    """Wyszukiwanie i krótkie podsumowanie oparte na treści publicznych stron."""
    query = query.strip()[:500]
    key = query.casefold()
    cached = WEB_SEARCH_CACHE.get(key)
    if cached and time.time() - cached[0] < 600:
        return cached[1]

    errors = []
    collected = []
    jobs = [
        ("DuckDuckGo HTML", lambda: _ddg_results(query, "html.duckduckgo.com", "/html/")),
        ("DuckDuckGo Lite", lambda: _ddg_results(query, "lite.duckduckgo.com", "/lite/")),
        ("Bing RSS", lambda: _bing_rss_results(query)),
    ]
    executor = ThreadPoolExecutor(max_workers=3)
    futures = {executor.submit(fn): name for name, fn in jobs}
    try:
        from concurrent.futures import as_completed
        for future in as_completed(futures, timeout=6):
            name = futures[future]
            try:
                candidate = future.result()
                for item in candidate:
                    host = urlparse(item.get("url", "")).netloc.casefold().removeprefix("www.")
                    if host and not any(urlparse(old.get("url", "")).netloc.casefold().removeprefix("www.") == host for old in collected):
                        collected.append(item)
                if len(collected) >= 8:
                    break
                if not candidate:
                    errors.append(name + ": brak wyników")
            except Exception as exc:
                errors.append(name + ": " + str(exc)[:100])
    except TimeoutError:
        errors.append("Część wyszukiwarek przekroczyła limit czasu.")
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    results = collected[:6]
    if results:
        fetcher = ThreadPoolExecutor(max_workers=min(4, len(results)))
        futures = [fetcher.submit(_fetch_article, item) for item in results[:4]]
        try:
            from concurrent.futures import as_completed
            for future in as_completed(futures, timeout=6):
                try:
                    item = future.result()
                    for pos, original in enumerate(results):
                        if original.get("url") == item.get("url"):
                            results[pos] = item
                            break
                except Exception:
                    pass
        except TimeoutError:
            pass
        finally:
            fetcher.shutdown(wait=False, cancel_futures=True)

        answer = _compose_researched_answer(query, results)
    else:
        answer = "Nie udało się uzyskać wyników z bezpłatnych wyszukiwarek. Spróbuj ponownie za chwilę lub zmień treść zapytania."
        if errors:
            answer += "\n\nSzczegóły: " + " | ".join(errors)

    # Nie wysyłamy pełnych treści artykułów do przeglądarki; tylko opis i metadane źródeł.
    public_results = [{k: item.get(k, "") for k in ("title", "url", "snippet", "engine", "published", "page_title")}
                      for item in results]
    result = {
        "query": query,
        "answer": answer,
        "results": public_results,
        "source": "DuckDuckGo / Bing RSS + treść stron źródłowych",
        "note": "M-AI odczytuje dostępny tekst stron i wiąże najważniejsze fragmenty z numerami źródeł. Linki prowadzą do publikacji źródłowych; sprawdź ich daty i kontekst.",
    }
    WEB_SEARCH_CACHE[key] = (time.time(), result)
    return result



def fetch_json_request(request, timeout=12):
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


init_db()


PAGE = r'''<!DOCTYPE html>
<html lang="pl"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>M-AI — Military-AI</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#090e13;--panel:#101922;--line:#22313c;--text:#eaf1f5;--muted:#81919c;--mint:#69e0bd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:Manrope,Arial,sans-serif}
.shell{min-height:100vh;display:grid;grid-template-columns:235px 1fr}.sidebar{border-right:1px solid var(--line);padding:28px 19px;background:#0b1218;display:flex;flex-direction:column}
.brand{font-size:17px;letter-spacing:1px}.brand b{color:var(--mint)}.brand small{display:block;color:var(--muted);font:9px 'DM Mono';margin-top:5px}
.side-label,.eyebrow{font:10px 'DM Mono';letter-spacing:1.5px;color:var(--mint)}.side-label{margin:55px 0 15px 9px;color:#627480}
.nav{display:block;padding:13px 12px;color:#9eacb6;text-decoration:none;border-radius:7px;margin:3px 0;font-size:13px}.nav:hover,.nav.active{background:#14252a;color:var(--mint)}
.note{margin-top:auto;border:1px solid var(--line);padding:14px;border-radius:8px;font:10px 'DM Mono';color:var(--mint)}.note small{display:block;color:var(--muted);margin-top:8px}
main{padding:30px 4%;max-width:1600px;width:100%;margin:auto}.topbar,.section-head,.selector,.assistant-title,footer{display:flex;align-items:center;justify-content:space-between}
h1{font-size:22px;margin:7px 0}.status,.live{font:9px 'DM Mono';letter-spacing:1px;color:var(--mint)}
.hero{margin:27px 0 20px;padding:32px 38px;border:1px solid #24413f;border-radius:12px;background:radial-gradient(ellipse at 80% 20%,#193d3b 0,transparent 45%),linear-gradient(110deg,#122127,#101922);display:flex;justify-content:space-between;align-items:center;min-height:190px}
.hero h2{font-size:35px;line-height:1.2;margin:12px 0}.hero em{font-style:normal;color:var(--mint)}.hero p{color:#9aabb5;font-size:13px;max-width:490px;line-height:1.7}.hero-mark{font:800 43px 'DM Mono';color:#365e5a}.hero-mark span{color:var(--mint)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px}.selector{padding:17px 21px;margin-bottom:27px}.selector h3,.section-head h3,.panel h3{margin:5px 0 0;font-size:17px}
select,input{background:#0b141a;border:1px solid #35504f;color:var(--text);padding:11px 13px;border-radius:6px;font:11px Manrope}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:14px}.stat{padding:18px;min-height:135px}.stat-icon{display:block;color:var(--mint);font-size:20px;margin-bottom:13px}.stat small,.details small{display:block;font:9px 'DM Mono';letter-spacing:1px;color:var(--muted)}.stat strong{display:block;font-size:20px;margin:9px 0 5px;overflow-wrap:anywhere}.muted{color:#71838e;font:10px 'DM Mono'}
.details{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.details small{font-size:8px;margin-bottom:5px}.details b{font-size:10px;font-weight:600;color:#d4dfe4}.desc,.disclaimer{font-size:10px;line-height:1.7;color:#91a2ac}.disclaimer{margin-top:12px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.economy-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px;margin-top:16px}.economy-card{padding:15px;min-width:0}.economy-card small{display:block;color:var(--muted);font:9px 'DM Mono';line-height:1.5}.economy-card strong{display:block;font-size:17px;margin:8px 0;overflow-wrap:anywhere}.economy-card .muted{display:block;line-height:1.6}.source-line{font-size:10px;color:#8da0aa;line-height:1.7;margin-top:14px}.source-line a{color:var(--mint)}.item{padding:18px}.item h4{font-size:16px;margin:3px 0 4px}
.lower{display:grid;grid-template-columns:.8fr 1.2fr;gap:13px;margin-top:25px}.spending,.assistant{padding:21px}.spending strong{display:block;color:var(--mint);font-size:25px;margin:20px 0 9px}.spending p{font-size:11px;color:#9aabb5;line-height:1.7}
.chatlog{height:180px;overflow:auto;padding:14px 0;display:flex;flex-direction:column;gap:9px}.bubble{max-width:90%;padding:10px 12px;border-radius:8px;font-size:11px;line-height:1.6;white-space:pre-wrap}.bot{background:#19262e;color:#c5d2d9;align-self:flex-start}.user{background:#16463e;color:#e3fff6;align-self:flex-end}
#chatform{display:flex;gap:8px}#question{flex:1;min-width:0}button{background:var(--mint);border:0;border-radius:6px;padding:11px 15px;font:10px 'DM Mono';font-weight:bold;color:#07130f;cursor:pointer}
footer{border-top:1px solid var(--line);margin-top:28px;padding:17px 0;color:var(--muted);font:9px 'DM Mono'}footer span{margin-left:auto;margin-right:18px}footer a{color:var(--mint);text-decoration:none}
#profile-panel{display:none;padding:14px;margin:12px 0;gap:8px;align-items:center}

.auth-cover{position:fixed;inset:0;z-index:1000;background:rgba(3,8,12,.96);display:flex;align-items:center;justify-content:center;padding:18px}
.auth-card{width:min(440px,100%);background:#101922;border:1px solid #35504f;border-radius:14px;padding:26px;box-shadow:0 20px 70px #0009}
.auth-card h2{margin:8px 0 6px}.auth-card p{color:#91a2ac;font-size:12px;line-height:1.6}.auth-card input{width:100%;margin:7px 0}.auth-actions{display:flex;gap:8px;margin:12px 0}.auth-actions button{flex:1}.auth-error{color:#ff9b9b;font-size:11px;min-height:18px}.auth-hidden{display:none!important}
.market-layout{display:grid;grid-template-columns:1fr;gap:14px}.market-search{display:flex;gap:8px;margin:16px 0;position:relative}.market-search input{flex:1;min-width:0}.suggestions{position:absolute;top:44px;left:0;right:0;background:#0b141a;border:1px solid #35504f;border-radius:8px;z-index:10;max-height:250px;overflow:auto}.suggestion{padding:10px 12px;border-bottom:1px solid #22313c;cursor:pointer;font-size:12px}.suggestion:hover{background:#19302e}.suggestion small{display:block;color:#81919c;margin-top:3px}.stock-detail{display:none;padding:18px;margin-top:14px}.stock-meta{display:flex;gap:16px;flex-wrap:wrap;color:#91a2ac;font-size:11px;margin:10px 0}.chart-wrap{height:320px;position:relative;margin-top:16px}.chart-wrap canvas{width:100%;height:100%;display:block}.chart-tooltip{position:absolute;z-index:4;pointer-events:none;background:#071018;border:1px solid #69e0bd;border-radius:7px;padding:8px 10px;color:#eaf1f5;font:11px 'DM Mono';line-height:1.55;white-space:nowrap;box-shadow:0 6px 24px #0008}.search-results{display:grid;gap:10px;margin-top:15px}.web-result{padding:13px;border:1px solid var(--line);border-radius:8px;background:#0c151c}.web-result a{color:var(--mint);font-size:13px;font-weight:700}.web-result p{font-size:11px;line-height:1.6;color:#9aabb5;margin:7px 0}.history-list{display:grid;gap:8px;margin-top:12px}.history-row{display:flex;justify-content:space-between;gap:12px;padding:10px;border-bottom:1px solid var(--line);font-size:11px}.history-row small{color:#81919c}.market-disclaimer{font-size:10px;color:#91a2ac;line-height:1.6;margin-top:12px}

@media(max-width:900px){.shell{grid-template-columns:1fr}.sidebar{display:none}.stats{grid-template-columns:repeat(2,1fr)}.economy-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.lower{grid-template-columns:1fr}}
@media(max-width:600px){main{padding:20px 4%}.hero{padding:22px}.hero h2{font-size:27px}.hero-mark{font-size:28px}.selector{align-items:flex-start;flex-direction:column;gap:12px}.selector select{width:100%}.grid,.economy-grid{grid-template-columns:1fr}footer{flex-wrap:wrap;gap:8px}footer span{margin:0}}
</style></head><body>
<div class="shell">
<aside class="sidebar"><div class="brand">◈ <b>M-AI</b><small>MILITARY-AI / COUNTRY INTELLIGENCE</small></div>
<div class="side-label">NAWIGACJA</div><a class="nav active" href="#top">▦ &nbsp; Panel główny</a><a class="nav" href="#overview">◎ &nbsp; Profil państwa</a><a class="nav" href="#economy">$ &nbsp; Gospodarka</a><a class="nav" href="#markets">▥ &nbsp; Giełdy</a><a class="nav" href="#websearch">⌕ &nbsp; Internet</a><a class="nav" href="#history">◷ &nbsp; Historia</a><a class="nav" href="#assistant">✳ &nbsp; Asystent M-AI</a>
<div class="note">● SYSTEM ONLINE<small>Dane publiczne • projekt edukacyjny</small></div></aside>
<main id="top"><header class="topbar"><div><div class="eyebrow">M-AI / MILITARY-AI</div><h1>Country Intelligence</h1><div id="profile-label" class="muted">Nie zalogowano</div></div><div style="display:flex;align-items:center;gap:10px"><button type="button" id="logout-button">WYLOGUJ</button><div class="status">● INTERFEJS GOTOWY</div></div></header>
<section class="hero"><div><div class="eyebrow">GLOBAL COUNTRY EXPLORER</div><h2>Analizuj państwa.<br><em>Odkrywaj dane.</em></h2><p>Publiczne dane o ludności, gospodarce, wydatkach wojskowych, personelu i ogólnych instytucjach obronnych.</p></div><div class="hero-mark">M-<span>◈</span>AI</div></section>
<section class="selector panel"><div><div class="eyebrow">OBSZAR ANALIZY</div><h3>Wybierz państwo</h3><span class="muted" id="country-count">Wczytywanie listy państw...</span></div><select id="country"><option value="PL">Polska</option></select></section>
<section id="overview"><div class="section-head"><div><div class="eyebrow">PUBLIC DATA OVERVIEW</div><h3 id="country-title">Polska</h3></div><span class="live">● WORLD BANK</span></div>
<div class="stats">
<article class="stat panel"><span class="stat-icon">◎</span><small>POPULACJA</small><strong id="population">—</strong><span class="muted" id="population-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">$</span><small>PKB (USD)</small><strong id="gdp">—</strong><span class="muted" id="gdp-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">▤</span><small>WYDATKI WOJSKOWE / PKB</small><strong id="defense">—</strong><span class="muted" id="defense-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">♙</span><small>PERSONEL WOJSKOWY</small><strong id="personnel">—</strong><span class="muted" id="personnel-year">Ładowanie</span></article></div>
<div class="stats">
<article class="stat panel"><span class="stat-icon">▣</span><small>WYDATKI WOJSKOWE (USD)</small><strong id="military-spending">—</strong><span class="muted" id="military-spending-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">♙</span><small>PERSONEL / 1000 MIESZKAŃCÓW</small><strong id="personnel-ratio">—</strong><span class="muted">Wskaźnik orientacyjny</span></article>
<article class="stat panel"><span class="stat-icon">⌖</span><small>STOLICA</small><strong id="capital">—</strong><span class="muted">Dane World Bank</span></article>
<article class="stat panel"><span class="stat-icon">▦</span><small>POWIERZCHNIA (KM²)</small><strong id="land-area">—</strong><span class="muted" id="land-area-year">Ładowanie</span></article></div><p class="source-line">Dane obronne: <a href="https://www.sipri.org/databases/milex" target="_blank" rel="noopener">SIPRI — wydatki wojskowe</a> · <a href="https://ourworldindata.org/grapher/military-personnel" target="_blank" rel="noopener">Our World in Data — personel</a> · <a href="https://datahelpdesk.worldbank.org/knowledgebase/articles/889392" target="_blank" rel="noopener">World Bank API</a>. Brak danych nie jest zamieniany na zero.</p></section>
<section class="panel" style="padding:22px;margin-top:24px" id="economy"><div class="eyebrow">ECONOMIC INTELLIGENCE / WORLD BANK</div><h3>Rozbudowany profil gospodarki</h3><p class="desc">Poniższe wartości są pobierane z publicznych szeregów danych Banku Światowego. Każda liczba ma własny rok obserwacji. Różne wskaźniki mogą pochodzić z różnych lat — nie należy traktować ich jako jednego pomiaru w tym samym czasie.</p><div class="economy-grid" id="economy-grid"><div class="economy-card panel"><small>STATUS DANYCH</small><strong>Wczytywanie…</strong><span class="muted">Łączenie z World Bank API</span></div></div><div class="source-line">Źródło: <a href="https://data.worldbank.org/" target="_blank" rel="noopener">World Bank Open Data</a> · <a href="https://datahelpdesk.worldbank.org/knowledgebase/articles/889392" target="_blank" rel="noopener">dokumentacja API</a>. Brak wartości oznacza brak dostępnej obserwacji, a nie zero.</div></section>
<section class="panel" style="padding:20px;margin-top:24px"><div class="eyebrow">PROFIL PAŃSTWA</div><h3>Informacje ogólne</h3><div class="details" style="margin-top:14px"><div><small>REGION</small><b id="region">—</b></div><div><small>GRUPA DOCHODOWA</small><b id="income-level">—</b></div></div><p class="desc">Raport obejmuje ludność, gospodarkę, wydatki wojskowe, personel wojskowy, powierzchnię i podstawowe informacje o państwie. Wartości pochodzą z publicznych baz danych; rok obserwacji jest wyświetlany przy każdym wskaźniku. Seria IISS/World Bank kończy się na 2020 r.; aplikacja porównuje ją z odrębną serią Correlates of War, której dane sięgają 2022 r., i pokazuje nowszą obserwację, jeśli jest dostępna. Definicje zbiorów są różne, dlatego źródło i rok są wyświetlane przy liczbie. Wskaźnik personelu na 1000 mieszkańców jest liczony tylko wtedy, gdy oba pomiary pochodzą z tego samego roku.</p><p class="disclaimer">Dane mogą być niepełne lub opóźnione. Wydatki wojskowe i liczebność personelu są wskaźnikami ogólnymi, a nie opisem gotowości lub rozmieszczenia sił.</p></section>
<section class="panel" style="padding:20px;margin-top:24px"><div class="eyebrow">STRUKTURA OBRONNA — W UJĘCIU OGÓLNYM</div><h3>Główne obszary działalności</h3><div class="grid" style="margin-top:14px"><article class="item panel"><h4>Siły lądowe</h4><p class="desc">Odpowiadają ogólnie za zadania obronne na obszarze lądowym.</p></article><article class="item panel"><h4>Siły powietrzne</h4><p class="desc">Zajmują się ochroną przestrzeni powietrznej, transportem i wsparciem ratownictwa.</p></article><article class="item panel"><h4>Siły morskie</h4><p class="desc">W państwach nadmorskich wspierają bezpieczeństwo morskie i ochronę żeglugi.</p></article><article class="item panel"><h4>Wsparcie i logistyka</h4><p class="desc">Obejmują łączność, szkolenie, opiekę medyczną, transport i utrzymanie infrastruktury.</p></article></div></section>
<section class="panel" id="markets" style="padding:22px;margin-top:24px">
<div class="eyebrow">GLOBAL EQUITY MARKETS</div><h3>Giełdy i notowania spółek</h3>
<p class="desc">Wyszukuj spółki według nazwy lub symbolu, otwieraj wykresy dziennych cen zamknięcia i sprawdzaj rynek notowania. Katalog spółek pochodzi z publicznego pliku SEC (spółki raportujące w USA), a historię cen aplikacja próbuje pobrać ze Stooq, a następnie z Yahoo Finance. To nie obejmuje wszystkich firm i nie są to notowania na żywo.</p>
<div class="market-search"><input id="stock-query" autocomplete="off" placeholder="Wpisz nazwę firmy lub ticker, np. Apple / AAPL"><button id="stock-search-button" type="button">SZUKAJ</button><div id="stock-suggestions" class="suggestions" hidden></div></div>
<div id="stock-status" class="muted">Darmowa wyszukiwarka spółek USA — bez klucza API.</div>
<div id="stock-detail" class="stock-detail panel"><div class="section-head"><div><div class="eyebrow">PROFIL SPÓŁKI</div><h3 id="stock-title">—</h3></div><span class="live" id="stock-symbol">—</span></div><div class="stock-meta" id="stock-meta"></div><div class="chart-wrap"><canvas id="stock-chart" aria-label="Wykres historycznych cen akcji"></canvas><div id="stock-tooltip" class="chart-tooltip" hidden></div></div><div id="stock-chart-note" class="market-disclaimer"></div></div>
<p class="market-disclaimer">Notowania mogą być opóźnione i nie są ofertą kupna ani sprzedaży. Źródła: SEC Company Tickers (katalog spółek raportujących w USA), Stooq i awaryjnie Yahoo Finance (historia dzienna). Brak gwarancji notowań na żywo; nie wszystkie symbole i giełdy są dostępne.</p>
</section>
<section class="panel" id="websearch" style="padding:22px;margin-top:24px"><div class="eyebrow">M-AI / WEB INTELLIGENCE</div><h3>Wyszukiwanie informacji w internecie</h3><p class="desc">Wpisz pytanie, a M-AI pobierze kontekst i źródła z wyszukiwarki. M-AI najpierw tworzy krótką odpowiedź z fragmentów znalezionych stron, a pod nią pokazuje linki do potwierdzenia informacji.</p><form id="web-search-form" class="market-search"><input id="web-query" placeholder="Czego mam poszukać w internecie?" required maxlength="500"><button type="submit">SZUKAJ W SIECI</button></form><div id="web-status" class="muted">Bezpłatne wyszukiwanie równoległe; odpowiedź jest podsumowaniem fragmentów wyników, a linki źródłowe są poniżej.</div><article id="web-answer" class="web-result" style="display:none;white-space:pre-wrap;line-height:1.7"></article><div id="web-results" class="search-results"></div></section>
<section class="panel" id="history" style="padding:22px;margin-top:24px"><div class="section-head"><div><div class="eyebrow">PERSONAL ACTIVITY</div><h3>Historia wyszukiwania</h3></div><button id="history-refresh" type="button">ODŚWIEŻ</button></div><div id="history-list" class="history-list"><span class="muted">Zaloguj się, aby zobaczyć historię.</span></div></section>
<section class="lower"><article class="panel spending"><div class="eyebrow">PUBLIC INDICATOR</div><h3>Wydatki wojskowe</h3><strong id="spending">—</strong><p>Wyświetlana jest wyłącznie wartość opublikowana w źródle. Jeśli źródło nie podaje liczby, panel pokazuje „Brak danych” — bez szacowania.</p></article>
<article class="panel assistant" id="assistant"><div class="assistant-title"><div><div class="eyebrow">INTERFEJS KONWERSACYJNY</div><h3>✳ M-AI Assistant</h3></div><span class="live">BETA</span></div>
<div class="chatlog" id="chatlog"><div class="bubble bot">Witaj w M-AI. Wybierz państwo z listy i zadaj pytanie o dostępne dane publiczne.</div></div><label style="display:flex;align-items:center;gap:8px;font-size:10px;color:#91a2ac;margin:0 0 10px"><input type="checkbox" id="chat-web-toggle" style="width:auto"> Szukaj też w internecie (bezpłatne wyniki wyszukiwania)</label><form id="chatform"><input id="question" placeholder="Zapytaj M-AI o dane lub informacje..." required><button>WYŚLIJ ↗</button></form></article></section>
<footer>M-AI <span>Projekt edukacyjny • dane mogą być niepełne lub opóźnione</span><a href="https://data.worldbank.org/" target="_blank" rel="noopener">WORLD BANK DATA ↗</a></footer>
</main></div>
<div id="auth-cover" class="auth-cover"><div class="auth-card"><div class="eyebrow">M-AI / SECURE ACCESS</div><h2>Witaj w M-AI</h2><p>Załóż konto lub zaloguj się, aby korzystać z giełdy, wyszukiwania internetowego i własnej historii.</p><div class="auth-actions"><button id="show-login" type="button">ZALOGUJ SIĘ</button><button id="show-register" type="button" style="background:#263640;color:#eaf1f5">STWÓRZ KONTO</button></div><form id="auth-form"><input id="auth-username" autocomplete="username" minlength="3" maxlength="32" placeholder="Nazwa użytkownika" required><input id="auth-password" type="password" autocomplete="current-password" minlength="10" maxlength="128" placeholder="Hasło (min. 10 znaków)" required><input id="auth-confirm" class="auth-hidden" type="password" autocomplete="new-password" minlength="10" maxlength="128" placeholder="Powtórz hasło"><button id="auth-submit" type="submit" style="width:100%;margin-top:8px">ZALOGUJ SIĘ</button></form><div id="auth-error" class="auth-error"></div><p class="market-disclaimer">Hasła są przechowywane jako skróty PBKDF2, nie jako zwykły tekst. Nie używaj hasła z innych ważnych kont.</p></div></div>
<script>
const $=id=>document.getElementById(id), country=$('country');
const fmt=n=>n==null?'Brak danych':new Intl.NumberFormat('pl-PL',{maximumFractionDigits:0}).format(n);
const money=n=>n==null?'Brak danych':'$'+new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(n);
const economyMeta={gdp_growth:['Wzrost PKB','percent'],gdp_per_capita:['PKB na mieszkańca','money'],inflation:['Inflacja CPI','percent'],unemployment:['Bezrobocie','percent'],exports:['Eksport towarów i usług','money'],imports:['Import towarów i usług','money'],exports_pct:['Eksport / PKB','percent'],imports_pct:['Import / PKB','percent'],fdi:['Inwestycje zagraniczne netto','money'],government_debt:['Dług publiczny / PKB','percent'],agriculture:['Rolnictwo / PKB','percent'],industry:['Przemysł / PKB','percent'],services:['Usługi / PKB','percent'],exchange_rate:['Kurs walutowy','number'],reserves:['Rezerwy międzynarodowe','money'],population_growth:['Przyrost ludności','percent'],urban_population:['Ludność miejska','percent']};
function renderEconomy(data){const root=$('economy-grid');root.innerHTML='';const indicators=data.indicators||{};Object.entries(economyMeta).forEach(([key,meta])=>{const item=indicators[key];const card=document.createElement('article');card.className='economy-card panel';const label=document.createElement('small');label.textContent=meta[0];const value=document.createElement('strong');let shown='Brak danych';if(item&&item.value!==null){if(meta[1]==='money')shown=money(item.value);else if(meta[1]==='percent')shown=Number(item.value).toLocaleString('pl-PL',{maximumFractionDigits:2})+'%';else shown=Number(item.value).toLocaleString('pl-PL',{maximumFractionDigits:4});}value.textContent=shown;const year=document.createElement('span');year.className='muted';year.textContent=item?'Rok obserwacji: '+item.year:'Brak obserwacji w źródle';card.append(label,value,year);const code=document.createElement('span');code.className='muted';code.textContent='Kod wskaźnika: '+((data.indicator_codes||{})[key]||'—');card.appendChild(code);if((data.indicator_codes||{})[key]){const link=document.createElement('a');link.href='https://data.worldbank.org/indicator/'+data.indicator_codes[key]+'?locations='+encodeURIComponent(data.iso3||data.code);link.target='_blank';link.rel='noopener';link.textContent='Otwórz źródło ↗';link.style='display:inline-block;margin-top:8px;color:var(--mint);font-size:10px';card.appendChild(link);}root.appendChild(card);});const balance=document.createElement('article');balance.className='economy-card panel';const bLabel=document.createElement('small');bLabel.textContent='Saldo eksportu i importu';const bValue=document.createElement('strong');bValue.textContent=data.trade_balance===null?'Brak danych':money(data.trade_balance);const bYear=document.createElement('span');bYear.className='muted';const exp=indicators.exports,imp=indicators.imports;bYear.textContent=exp&&imp?'Obliczenie z eksportu ('+exp.year+') i importu ('+imp.year+')':'Nie można obliczyć bez obu wartości';balance.append(bLabel,bValue,bYear);root.appendChild(balance);}
async function loadCountries(){
 try{
  const response=await fetch('/api/countries'); if(!response.ok)throw Error('countries');
  const rows=await response.json(), previous=country.value||'PL'; country.innerHTML='';
  if(!Array.isArray(rows)||!rows.length)throw Error('empty country list');
  rows.forEach(item=>{const option=document.createElement('option');option.value=item.code;option.textContent=item.name;country.appendChild(option);});
  country.value=rows.some(item=>item.code===previous)?previous:(rows.some(item=>item.code==='PL')?'PL':rows[0].code);
  $('country-count').textContent='Państwa i gospodarki w katalogu World Bank: '+rows.length;
 }catch(error){$('country-count').textContent='Nie można pobrać pełnego katalogu państw z World Bank API. Odśwież stronę za chwilę.';}
}
let authMode='login';
function setAuthMode(mode){authMode=mode;$('auth-confirm').classList.toggle('auth-hidden',mode!=='register');$('auth-submit').textContent=mode==='register'?'STWÓRZ KONTO':'ZALOGUJ SIĘ';$('auth-error').textContent='';$('auth-password').autocomplete=mode==='register'?'new-password':'current-password';}
$('show-login').addEventListener('click',()=>setAuthMode('login'));
$('show-register').addEventListener('click',()=>setAuthMode('register'));
async function checkSession(){try{const r=await fetch('/api/me');const d=await r.json();if(r.ok&&d.user){$('auth-cover').classList.add('auth-hidden');$('profile-label').textContent='Zalogowano: '+d.user;loadHistory();}else{$('auth-cover').classList.remove('auth-hidden');}}catch(e){$('auth-error').textContent='Nie można połączyć się z serwerem.';}}
$('auth-form').addEventListener('submit',async e=>{e.preventDefault();$('auth-error').textContent='';const username=$('auth-username').value.trim(),password=$('auth-password').value,confirm=$('auth-confirm').value;if(authMode==='register'&&password!==confirm){$('auth-error').textContent='Hasła nie są identyczne.';return;}try{const r=await fetch('/api/'+(authMode==='register'?'register':'login'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password,confirm})});const d=await r.json();if(!r.ok)throw Error(d.error||'Nie udało się zalogować.');$('auth-cover').classList.add('auth-hidden');$('profile-label').textContent='Zalogowano: '+d.user;loadHistory();}catch(err){$('auth-error').textContent=err.message;}});
$('logout-button').addEventListener('click',async()=>{await fetch('/api/logout',{method:'POST'});$('auth-cover').classList.remove('auth-hidden');$('profile-label').textContent='Nie zalogowano';});
checkSession();
async function loadCountry(){
 if(!country.value)return;
 $('country-title').textContent=country.options[country.selectedIndex].text;
 try{
  const response=await fetch('/api/country/'+country.value),data=await response.json();if(!response.ok)throw Error('country');
  $('population').textContent=data.population?fmt(data.population.value):'Brak danych';$('population-year').textContent=data.population?'Rok: '+data.population.year:'Brak danych';
  $('gdp').textContent=data.gdp?money(data.gdp.value):'Brak danych';$('gdp-year').textContent=data.gdp?'Rok: '+data.gdp.year:'Brak danych';
  $('defense').textContent=data.defense_share?Number(data.defense_share.value).toFixed(2)+'%':'Brak danych';$('defense-year').textContent=data.defense_share?'Rok: '+data.defense_share.year+' · '+(data.defense_share_source||'źródło publiczne'):'Brak danych w źródle';
  $('personnel').textContent=data.personnel?fmt(data.personnel.value):'Brak danych';$('personnel-year').textContent=data.personnel?'Rok: '+data.personnel.year+' · '+(data.personnel_source||'źródło publiczne'):'Brak danych w źródle';
  $('military-spending').textContent=data.reported_spending!=null?money(data.reported_spending):'Brak danych';
  $('military-spending-year').textContent=data.military_expenditure?'Rok: '+data.military_expenditure.year+' · '+(data.military_expenditure_source||'źródło publiczne'):'Brak danych w źródle';
  $('personnel-ratio').textContent=data.personnel_per_1000!=null?Number(data.personnel_per_1000).toFixed(2):'Brak danych';
  $('capital').textContent=data.capital||'Brak danych';$('region').textContent=data.region||'Brak danych';$('income-level').textContent=data.income_level||'Brak danych';
  $('land-area').textContent=data.land_area?fmt(data.land_area.value):'Brak danych';$('land-area-year').textContent=data.land_area?'Rok: '+data.land_area.year:'Brak danych';
  $('spending').textContent=data.reported_spending!=null?money(data.reported_spending):'Brak danych';
  renderEconomy(data);
 }catch(error){['population','gdp','defense','personnel','military-spending','personnel-ratio','capital','region','income-level','land-area','spending'].forEach(id=>$(id).textContent='Niedostępne');$('population-year').textContent='Sprawdź połączenie';}
}
country.addEventListener('change',loadCountry);
$('chatform').addEventListener('submit',async event=>{event.preventDefault();const message=$('question').value.trim();if(!message)return;$('question').value='';await askAssistant(message);});
async function askAssistant(message){
 addBubble(message,'user');
 try{const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({country:country.value,message,web_search:$('chat-web-toggle').checked})});const data=await response.json();addBubble(data.answer,'bot');}
 catch(error){addBubble('Nie udało się połączyć z serwerem. Sprawdź internet.','bot');}
}
function addBubble(message,who){const element=document.createElement('div');element.className='bubble '+who;element.textContent=message;$('chatlog').appendChild(element);$('chatlog').scrollTop=$('chatlog').scrollHeight;}
loadCountries().then(loadCountry);

// Giełda: sugestie z serwera, wykres cen dziennych.
let stockTimer=null, activeStock=null;
$('stock-query').addEventListener('input',()=>{clearTimeout(stockTimer);const q=$('stock-query').value.trim();if(q.length<2){$('stock-suggestions').hidden=true;return;}stockTimer=setTimeout(()=>searchStocks(q,false),550);});
$('stock-search-button').addEventListener('click',()=>searchStocks($('stock-query').value,true));
async function searchStocks(q,openFirst){if(q.trim().length<2)return;$('stock-status').textContent='Wyszukiwanie w publicznym katalogu SEC…';try{const r=await fetch('/api/stocks/search?q='+encodeURIComponent(q));const d=await r.json();if(!r.ok)throw Error(d.error||'Błąd wyszukiwania');const box=$('stock-suggestions');box.innerHTML='';(d.results||[]).forEach(item=>{const el=document.createElement('div');el.className='suggestion';const name=document.createElement('b');name.textContent=item.name+' ('+item.symbol+')';const meta=document.createElement('small');meta.textContent=[item.exchange,item.country].filter(Boolean).join(' · ');el.append(name,meta);el.addEventListener('click',()=>openStock(item));box.appendChild(el);});box.hidden=!(d.results||[]).length;$('stock-status').textContent=d.results?.length?'Znaleziono '+d.results.length+' wyników. Wybierz firmę.':'Nie znaleziono spółki w katalogu SEC (spółki raportujące w USA).';if(openFirst&&d.results?.length)openStock(d.results[0]);}catch(e){$('stock-status').textContent=e.message;}}
let activeStockPoints=[];
async function openStock(item){
 activeStock=item;$('stock-suggestions').hidden=true;$('stock-detail').style.display='block';
 $('stock-title').textContent=item.name;$('stock-symbol').textContent=item.symbol;
 $('stock-meta').textContent=[item.exchange,item.country].filter(Boolean).join(' · ')||'Szczegóły spółki zależą od danych dostawcy';
 $('stock-chart-note').textContent='Pobieranie historii…';
 try{
  const r=await fetch('/api/stocks/history?symbol='+encodeURIComponent(item.symbol));
  const d=await r.json();if(!r.ok)throw Error(d.error||'Brak historii');
  activeStockPoints=d.history||[];drawStockChart(activeStockPoints);
  $('stock-chart-note').textContent=(d.note||'')+' Źródło: '+(d.source||'')+'. Ostatni dostępny dzień: '+(d.last_updated||'brak danych')+'.';
 }catch(e){activeStockPoints=[];$('stock-chart-note').textContent=e.message;drawStockChart([]);}
}
let stockChartGeometry=null;
function drawStockChart(points){
 const canvas=$('stock-chart'),tooltip=$('stock-tooltip'),rect=canvas.getBoundingClientRect();
 const ratio=window.devicePixelRatio||1,w=Math.max(300,rect.width),h=Math.max(180,rect.height);
 canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
 const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
 ctx.font='10px Manrope';ctx.fillStyle='#91a2ac';
 const valid=points.filter(p=>Number.isFinite(Number(p.close))&&p.date).map(p=>({...p,close:Number(p.close)}));
 if(!valid.length){ctx.fillText('Brak historii do narysowania',12,25);stockChartGeometry=null;tooltip.hidden=true;return;}
 const values=valid.map(p=>p.close),min=Math.min(...values),max=Math.max(...values),range=max-min||1;
 const plot={left:62,right:w-18,top:22,bottom:h-42};
 const xAt=i=>plot.left+(plot.right-plot.left)*(i/Math.max(1,valid.length-1));
 const yAt=v=>plot.bottom-(v-min)/range*(plot.bottom-plot.top);
 // Siatka i oznaczenia osi Y.
 for(let i=0;i<5;i++){
  const y=plot.top+(plot.bottom-plot.top)*i/4;
  const value=max-(max-min)*i/4;
  ctx.strokeStyle='#263640';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(plot.left,y);ctx.lineTo(plot.right,y);ctx.stroke();
  ctx.fillStyle='#91a2ac';ctx.textAlign='right';ctx.fillText(value.toLocaleString('pl-PL',{maximumFractionDigits:2}),plot.left-8,y+3);
 }
 // Oś X: daty na początku, w środku i na końcu szeregu.
 const dateIndexes=[0,Math.floor((valid.length-1)/2),valid.length-1].filter((v,i,a)=>a.indexOf(v)===i);
 ctx.textAlign='center';ctx.fillStyle='#91a2ac';
 dateIndexes.forEach(i=>{const d=valid[i].date;const label=d.length>=10?d.slice(8,10)+'.'+d.slice(5,7)+'.'+d.slice(2,4):d;ctx.fillText(label,xAt(i),h-16);});
 // Linia cen.
 ctx.beginPath();valid.forEach((p,i)=>{const x=xAt(i),y=yAt(p.close);if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});
 ctx.strokeStyle='#69e0bd';ctx.lineWidth=2;ctx.stroke();
 stockChartGeometry={points:valid,plot,xAt,yAt,w,h};tooltip.hidden=true;
}
const stockCanvas=$('stock-chart');
stockCanvas.addEventListener('mousemove',event=>{
 if(!stockChartGeometry)return;
 const g=stockChartGeometry,rect=stockCanvas.getBoundingClientRect(),x=event.clientX-rect.left;
 if(x<g.plot.left||x>g.plot.right){$('stock-tooltip').hidden=true;return;}
 const fraction=(x-g.plot.left)/(g.plot.right-g.plot.left);
 const index=Math.max(0,Math.min(g.points.length-1,Math.round(fraction*(g.points.length-1))));
 const point=g.points[index],px=g.xAt(index),py=g.yAt(point.close),tip=$('stock-tooltip');
 const date=point.date;const price=point.close.toLocaleString('pl-PL',{minimumFractionDigits:2,maximumFractionDigits:4});
 tip.textContent=date+' · '+price+(point.currency?' '+point.currency:'');tip.hidden=false;
 const left=Math.max(4,Math.min(rect.width-190,px+12));const top=Math.max(4,Math.min(rect.height-48,py-42));
 tip.style.left=left+'px';tip.style.top=top+'px';
});
stockCanvas.addEventListener('mouseleave',()=>{$('stock-tooltip').hidden=true;});
window.addEventListener('resize',()=>{if(activeStockPoints.length)drawStockChart(activeStockPoints);});

// Wyszukiwanie internetowe i historia konta.
$('web-search-form').addEventListener('submit',async e=>{e.preventDefault();const q=$('web-query').value.trim();if(!q)return;$('web-status').textContent='Wyszukiwanie w internecie…';$('web-results').innerHTML='';try{const r=await fetch('/api/web/search?q='+encodeURIComponent(q));const d=await r.json();if(!r.ok)throw Error(d.error||'Nie udało się wyszukać');renderWebResults(d.results||[],d.answer||'');$('web-status').textContent=d.note||'Wyniki wyszukiwania';loadHistory();}catch(err){$('web-status').textContent=err.message;}});
function renderWebResults(results,answer=''){const answerBox=$('web-answer');answerBox.style.display=answer?'block':'none';answerBox.textContent=answer;const root=$('web-results');root.innerHTML='';if(!results.length){root.textContent='Brak dodatkowych linków źródłowych.';return;}results.forEach(item=>{const card=document.createElement('article');card.className='web-result';const a=document.createElement('a');a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=item.page_title||item.title||item.url;const p=document.createElement('p');p.textContent=item.snippet||'Opis niedostępny — odpowiedź może korzystać z odczytanej treści strony.';const meta=document.createElement('small');meta.className='muted';meta.textContent=[item.engine,item.published?'Publikacja: '+item.published:''].filter(Boolean).join(' · ');const url=document.createElement('small');url.className='muted';url.textContent=item.url;card.append(a,p,meta,url);root.appendChild(card);});}
$('history-refresh').addEventListener('click',loadHistory);
async function loadHistory(){try{const r=await fetch('/api/history');const d=await r.json();if(!r.ok)throw Error(d.error||'Zaloguj się');const root=$('history-list');root.innerHTML='';if(!d.items?.length){root.textContent='Brak wcześniejszych wyszukiwań.';return;}d.items.forEach(item=>{const row=document.createElement('div');row.className='history-row';const q=document.createElement('span');q.textContent=item.query;const meta=document.createElement('small');meta.textContent=item.category+' · '+new Date(item.created_at*1000).toLocaleString('pl-PL');row.append(q,meta);root.appendChild(row);});}catch(e){$('history-list').textContent=e.message;}}
</script></body></html>'''


def json_response(handler, payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    if getattr(handler, "response_cookie", None):
        handler.send_header("Set-Cookie", handler.response_cookie)
    handler.end_headers()
    handler.wfile.write(body)


class MilitaryAIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/api/me":
            user = current_user(self)
            json_response(self, {"user": user})
            return
        if parsed.path == "/api/history":
            user = require_user(self)
            if not user:
                return
            with db_connect() as conn:
                rows = conn.execute("SELECT category, query, created_at FROM search_history WHERE username=? ORDER BY id DESC LIMIT 50", (user,)).fetchall()
            json_response(self, {"items": [dict(row) for row in rows]})
            return
        if parsed.path == "/api/countries":
            countries = get_countries()
            if not countries:
                json_response(self, {"error": "World Bank API jest chwilowo niedostępne"}, 503)
            else:
                json_response(self, countries)
            return
        if parsed.path.startswith("/api/country/"):
            code = parsed.path.rsplit("/", 1)[-1].upper()
            data = country_data(code)
            if data is None:
                json_response(self, {"error": "Nieznane państwo"}, 404)
            else:
                json_response(self, data)
            return
        if parsed.path == "/api/stocks/search":
            user = require_user(self)
            if not user:
                return
            query = params.get("q", [""])[0].strip()
            if len(query) < 2:
                json_response(self, {"results": []})
                return
            try:
                results = stock_search(query)
                save_history(user, "Giełda", query)
                json_response(self, {"results": results, "source": "SEC Company Tickers"})
            except Exception as exc:
                json_response(self, {"error": str(exc)}, 503)
            return
        if parsed.path == "/api/stocks/history":
            user = require_user(self)
            if not user:
                return
            symbol = params.get("symbol", [""])[0].strip()
            if not re.fullmatch(r"[A-Za-z0-9.\-_^]{1,30}", symbol):
                json_response(self, {"error": "Nieprawidłowy symbol spółki."}, 400)
                return
            try:
                json_response(self, stock_history(symbol))
            except Exception as exc:
                json_response(self, {"error": str(exc)}, 503)
            return
        if parsed.path == "/api/web/search":
            user = require_user(self)
            if not user:
                return
            query = params.get("q", [""])[0].strip()
            if len(query) < 2:
                json_response(self, {"error": "Wpisz dłuższe zapytanie."}, 400)
                return
            if is_restricted_search(query):
                json_response(self, {"error": "M-AI nie wyszukuje instrukcji, zakupu ani używania broni lub treści ułatwiających przemoc. Możesz pytać o ogólną historię, bezpieczeństwo i publiczne dane państw."}, 403)
                return
            try:
                result = brave_context(query)
                save_history(user, "Internet", query)
                json_response(self, result)
            except Exception as exc:
                json_response(self, {"error": str(exc)}, 503)
            return
        json_response(self, {"error": "Nie znaleziono strony"}, 404)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 100_000:
            raise ValueError("Nieprawidłowy rozmiar danych.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_POST(self):
        path = urlparse(self.path).path
        if path in ("/api/register", "/api/login"):
            try:
                body = self._read_json()
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                json_response(self, {"error": "Nieprawidłowe dane."}, 400)
                return
            username = str(body.get("username", "")).strip()
            password = str(body.get("password", ""))
            confirm = str(body.get("confirm", ""))
            if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
                json_response(self, {"error": "Nazwa musi mieć 3–32 znaki: litery, cyfry, kropka, myślnik lub podkreślenie."}, 400)
                return
            if len(password) < 10 or len(password) > 128:
                json_response(self, {"error": "Hasło musi mieć od 10 do 128 znaków."}, 400)
                return
            try:
                with db_connect() as conn:
                    if path == "/api/register":
                        if password != confirm:
                            json_response(self, {"error": "Hasła nie są identyczne."}, 400)
                            return
                        salt = secrets.token_hex(16)
                        digest = password_digest(password, salt)
                        conn.execute("INSERT INTO users(username, salt, password_hash, created_at) VALUES(?,?,?,?)", (username, salt, digest, int(time.time())))
                    else:
                        row = conn.execute("SELECT username, salt, password_hash FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
                        if not row or not hmac.compare_digest(password_digest(password, row["salt"]), row["password_hash"]):
                            json_response(self, {"error": "Nieprawidłowa nazwa użytkownika lub hasło."}, 401)
                            return
                        username = row["username"]
                create_session(self, username)
                json_response(self, {"user": username})
            except sqlite3.IntegrityError:
                json_response(self, {"error": "Ta nazwa użytkownika jest już zajęta."}, 409)
            except sqlite3.Error:
                json_response(self, {"error": "Błąd bazy danych. Sprawdź konfigurację pamięci trwałej."}, 500)
            return
        if path == "/api/logout":
            cookie = SimpleCookie()
            cookie.load(self.headers.get("Cookie", ""))
            morsel = cookie.get("mai_session")
            if morsel:
                token_hash = hashlib.sha256(morsel.value.encode("utf-8")).hexdigest()
                with db_connect() as conn:
                    conn.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
            secure = "; Secure" if self.headers.get("X-Forwarded-Proto", "").lower() == "https" else ""
            self.response_cookie = "mai_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0" + secure
            json_response(self, {"ok": True})
            return
        if path != "/api/chat":
            json_response(self, {"error": "Nie znaleziono endpointu"}, 404)
            return
        user = require_user(self)
        if not user:
            return
        try:
            body = self._read_json()
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            json_response(self, {"answer": "Nieprawidłowe dane wysłane do czatu."}, 400)
            return

        code = str(body.get("country", "PL")).upper()
        question_original = str(body.get("message", "")).strip()[:500]
        question = question_original.lower()
        if not question_original:
            json_response(self, {"answer": "Wpisz pytanie."}, 400)
            return
        save_history(user, "Asystent", question_original)

        # Gdy użytkownik włączy wyszukiwanie, M-AI dołącza rzeczywiste źródła z sieci.
        if body.get("web_search"):
            if is_restricted_search(question_original):
                json_response(self, {"answer": "M-AI nie wyszukuje instrukcji, zakupu ani używania broni lub treści ułatwiających przemoc. Mogę pomóc w ogólnej historii, bezpieczeństwie i publicznych danych państw."}, 403)
                return
            try:
                result = brave_context(question_original)
                answer = result.get("answer") or "Wyszukiwarka nie zwróciła podsumowania."
                if result["results"]:
                    answer += "\n\nŹRÓDŁA DO SPRAWDZENIA\n" + "\n".join(
                        f"{i+1}. {item['title']} — {item['url']}" for i, item in enumerate(result["results"][:5])
                    )
                answer += "\n\nSprawdź publikacje źródłowe i ich daty. To informacja edukacyjna, nie porada inwestycyjna."
                json_response(self, {"answer": answer, "sources": result["results"]})
            except Exception as exc:
                json_response(self, {"answer": str(exc)}, 503)
            return

        data = country_data(code)
        if data is None:
            json_response(self, {"answer": "Wybierz państwo z listy."})
            return

        def show(item, suffix=""):
            return "Brak danych w World Bank" if not item else f"{item['value']:,.2f}{suffix} (rok {item['year']})"

        indicators = data.get("indicators", {})
        def economy_line(key, label, suffix=""):
            return f"{label}: {show(indicators.get(key), suffix)}"

        economy_report = "\n".join([
            economy_line("gdp_growth", "Wzrost PKB", "%"), economy_line("gdp_per_capita", "PKB na mieszkańca", " USD"),
            economy_line("inflation", "Inflacja CPI", "%"), economy_line("unemployment", "Bezrobocie", "%"),
            economy_line("exports", "Eksport towarów i usług", " USD"), economy_line("imports", "Import towarów i usług", " USD"),
            economy_line("government_debt", "Dług publiczny", "% PKB"), economy_line("fdi", "Inwestycje zagraniczne netto", " USD"),
            economy_line("agriculture", "Rolnictwo — udział w PKB", "%"), economy_line("industry", "Przemysł — udział w PKB", "%"),
            economy_line("services", "Usługi — udział w PKB", "%"),
        ])
        if any(word in question for word in ["pełny", "raport", "wszystkie", "kraj"]):
            ratio = f"{data['personnel_per_1000']:.2f}" if data["personnel_per_1000"] is not None else "brak danych"
            answer = (f"RAPORT PUBLICZNY: {data['name']}\n\nLudność: {show(data['population'])}\nPKB: {show(data['gdp'], ' USD')}\n"
                      f"Wydatki wojskowe: {show(data['defense_share'], '%')}\nWydatki wojskowe w USD: {show(data['military_expenditure'], ' USD')}\n"
                      f"Personel wojskowy: {show(data['personnel'])}\nPowierzchnia: {show(data['land_area'], ' km²')}\nStolica: {data['capital']}\nRegion: {data['region']}\n"
                      f"Personel na 1000 mieszkańców: {ratio}\n\nGOSPODARKA\n{economy_report}\n\nŹródło: World Bank. Każdy wskaźnik ma swój rok obserwacji.")
        elif any(word in question for word in ["inflac", "bezroboc", "eksport", "import", "dług", "inwestyc", "przemysł", "rolnictw", "usług", "wzrost", "gospodar", "ekonom", "pkb na mieszkańca"]):
            answer = f"DANE GOSPODARCZE — {data['name']}\n{economy_report}\n\nŹródło: World Bank. Brakujące obserwacje są oznaczone jako brak danych."
        elif any(word in question for word in ["ludność", "popul", "mieszkań"]):
            answer = f"Ludność kraju {data['name']}: {show(data['population'])}."
        elif any(word in question for word in ["żołnier", "personel", "wojsko", "wojskowych"]):
            answer = f"Personel wojskowy: {show(data['personnel'])}. To zagregowany wskaźnik publiczny."
        elif any(word in question for word in ["budżet", "wydatk", "pieni", "obron"]):
            answer = f"Wydatki wojskowe: {show(data['military_expenditure'], ' USD')}; udział w PKB: {show(data['defense_share'], '%')}."
        elif "pkb" in question:
            answer = f"PKB: {show(data['gdp'], ' USD')}\nPKB na mieszkańca: {show(indicators.get('gdp_per_capita'), ' USD')}\nWzrost PKB: {show(indicators.get('gdp_growth'), '%')}."
        else:
            answer = (f"Wybrane państwo: {data['name']}. M-AI może pokazać publiczne dane o gospodarce i obronności. "
                      "Aby wyszukać aktualne informacje w internecie, zaznacz opcję „Szukaj też w internecie” pod polem czatu.")
        json_response(self, {"answer": answer})

    def log_message(self, log_format, *args):
        print("[M-AI]", log_format % args)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"M-AI — Military-AI uruchomione na porcie {port}")
    server = ThreadingHTTPServer(("0.0.0.0", port), MilitaryAIHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Zamykanie serwera...")
    finally:
        server.server_close()
