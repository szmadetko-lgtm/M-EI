# M-AI — MILITARY-AI
# Edukacyjny panel publicznych danych o państwach.
# Uruchom lokalnie: python app.py

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, urlencode
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import json
import os
import time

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
    "population": "SP.POP.TOTL",
    "gdp": "NY.GDP.MKTP.CD",
    "defense_share": "MS.MIL.XPND.GD.ZS",
    "military_expenditure": "MS.MIL.XPND.CD",
    "personnel": "MS.MIL.TOTL.P1",
    "land_area": "AG.LND.TOTL.K2",
}

COUNTRY_LIST_CACHE = None
COUNTRY_LIST_CACHE_AT = 0


def fetch_json(url, timeout=12):
    request = urlopen(url, timeout=timeout)
    with request as response:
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

    # Lista awaryjna, gdy zewnętrzne API jest chwilowo niedostępne.
    return [
        {"code": code, "name": name, "capital": "Brak danych", "region": "Brak danych", "income_level": "Brak danych"}
        for code, name in sorted(COUNTRY_NAMES_PL.items(), key=lambda pair: pair[1].casefold())
    ]


def latest_value(country_code, indicator):
    url = (
        f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator}?"
        + urlencode({"format": "json", "per_page": 20})
    )
    try:
        payload = fetch_json(url, timeout=10)
        rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []
        for row in rows:
            if row.get("value") is not None:
                return {"value": row["value"], "year": row.get("date", "")}
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError):
        pass
    return None


def country_data(code):
    country = next((item for item in get_countries() if item["code"] == code), None)
    if country is None:
        return None

    raw = {key: latest_value(code, indicator) for key, indicator in INDICATORS.items()}
    gdp = raw["gdp"]["value"] if raw["gdp"] else None
    defense_share = raw["defense_share"]["value"] if raw["defense_share"] else None
    estimated_spending = gdp * defense_share / 100 if gdp is not None and defense_share is not None else None
    reported_spending = raw["military_expenditure"]["value"] if raw["military_expenditure"] else estimated_spending
    population = raw["population"]["value"] if raw["population"] else None
    personnel = raw["personnel"]["value"] if raw["personnel"] else None
    personnel_per_1000 = personnel / population * 1000 if personnel is not None and population else None

    return {
        "code": code,
        "name": country["name"],
        "capital": country["capital"],
        "region": country["region"],
        "income_level": country["income_level"],
        "population": raw["population"],
        "gdp": raw["gdp"],
        "defense_share": raw["defense_share"],
        "military_expenditure": raw["military_expenditure"],
        "personnel": raw["personnel"],
        "land_area": raw["land_area"],
        "personnel_per_1000": personnel_per_1000,
        "estimated_spending": estimated_spending,
        "reported_spending": reported_spending,
    }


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
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.item{padding:18px}.item h4{font-size:16px;margin:3px 0 4px}
.lower{display:grid;grid-template-columns:.8fr 1.2fr;gap:13px;margin-top:25px}.spending,.assistant{padding:21px}.spending strong{display:block;color:var(--mint);font-size:25px;margin:20px 0 9px}.spending p{font-size:11px;color:#9aabb5;line-height:1.7}
.chatlog{height:180px;overflow:auto;padding:14px 0;display:flex;flex-direction:column;gap:9px}.bubble{max-width:90%;padding:10px 12px;border-radius:8px;font-size:11px;line-height:1.6;white-space:pre-wrap}.bot{background:#19262e;color:#c5d2d9;align-self:flex-start}.user{background:#16463e;color:#e3fff6;align-self:flex-end}
#chatform{display:flex;gap:8px}#question{flex:1;min-width:0}button{background:var(--mint);border:0;border-radius:6px;padding:11px 15px;font:10px 'DM Mono';font-weight:bold;color:#07130f;cursor:pointer}
footer{border-top:1px solid var(--line);margin-top:28px;padding:17px 0;color:var(--muted);font:9px 'DM Mono'}footer span{margin-left:auto;margin-right:18px}footer a{color:var(--mint);text-decoration:none}
#profile-panel{display:none;padding:14px;margin:12px 0;gap:8px;align-items:center}
@media(max-width:900px){.shell{grid-template-columns:1fr}.sidebar{display:none}.stats{grid-template-columns:repeat(2,1fr)}.lower{grid-template-columns:1fr}}
@media(max-width:600px){main{padding:20px 4%}.hero{padding:22px}.hero h2{font-size:27px}.hero-mark{font-size:28px}.selector{align-items:flex-start;flex-direction:column;gap:12px}.selector select{width:100%}.grid{grid-template-columns:1fr}footer{flex-wrap:wrap;gap:8px}footer span{margin:0}}
</style></head><body>
<div class="shell">
<aside class="sidebar"><div class="brand">◈ <b>M-AI</b><small>MILITARY-AI / COUNTRY INTELLIGENCE</small></div>
<div class="side-label">NAWIGACJA</div><a class="nav active" href="#top">▦ &nbsp; Panel główny</a><a class="nav" href="#overview">◎ &nbsp; Profil państwa</a><a class="nav" href="#assistant">✳ &nbsp; Asystent M-AI</a>
<div class="note">● SYSTEM ONLINE<small>Dane publiczne • projekt edukacyjny</small></div></aside>
<main id="top"><header class="topbar"><div><div class="eyebrow">M-AI / MILITARY-AI</div><h1>Country Intelligence</h1><div id="profile-label" class="muted">Profil: gość</div></div><div style="display:flex;align-items:center;gap:10px"><button type="button" id="profile-toggle">USTAW NAZWĘ</button><div class="status">● INTERFEJS GOTOWY</div></div></header>
<div id="profile-panel" class="panel"><label for="profile-input" class="muted">Twoja nazwa:</label><input id="profile-input" maxlength="32" placeholder="Wpisz nazwę..."/><button type="button" id="profile-save">ZAPISZ</button><button type="button" id="profile-cancel" style="background:#263640;color:#eaf1f5">ZAMKNIJ</button></div>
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
<article class="stat panel"><span class="stat-icon">▦</span><small>POWIERZCHNIA (KM²)</small><strong id="land-area">—</strong><span class="muted" id="land-area-year">Ładowanie</span></article></div></section>
<section class="panel" style="padding:20px;margin-top:24px"><div class="eyebrow">PROFIL PAŃSTWA</div><h3>Informacje ogólne</h3><div class="details" style="margin-top:14px"><div><small>REGION</small><b id="region">—</b></div><div><small>GRUPA DOCHODOWA</small><b id="income-level">—</b></div></div><p class="desc">Raport obejmuje ludność, gospodarkę, wydatki wojskowe, personel wojskowy, powierzchnię i podstawowe informacje o państwie. Wartości pochodzą z publicznych baz danych, a przy każdej liczbie podawany jest rok.</p><p class="disclaimer">Dane mogą być niepełne lub opóźnione. Wydatki wojskowe i liczebność personelu są wskaźnikami ogólnymi, a nie opisem gotowości lub rozmieszczenia sił.</p></section>
<section class="panel" style="padding:20px;margin-top:24px"><div class="eyebrow">STRUKTURA OBRONNA — W UJĘCIU OGÓLNYM</div><h3>Główne obszary działalności</h3><div class="grid" style="margin-top:14px"><article class="item panel"><h4>Siły lądowe</h4><p class="desc">Odpowiadają ogólnie za zadania obronne na obszarze lądowym.</p></article><article class="item panel"><h4>Siły powietrzne</h4><p class="desc">Zajmują się ochroną przestrzeni powietrznej, transportem i wsparciem ratownictwa.</p></article><article class="item panel"><h4>Siły morskie</h4><p class="desc">W państwach nadmorskich wspierają bezpieczeństwo morskie i ochronę żeglugi.</p></article><article class="item panel"><h4>Wsparcie i logistyka</h4><p class="desc">Obejmują łączność, szkolenie, opiekę medyczną, transport i utrzymanie infrastruktury.</p></article></div></section>
<section class="lower"><article class="panel spending"><div class="eyebrow">PUBLIC INDICATOR</div><h3>Wydatki wojskowe</h3><strong id="spending">—</strong><p>Wartość raportowana przez World Bank; jeśli jej brak, strona pokazuje szacunek obliczony z PKB i udziału wydatków wojskowych.</p></article>
<article class="panel assistant" id="assistant"><div class="assistant-title"><div><div class="eyebrow">INTERFEJS KONWERSACYJNY</div><h3>✳ M-AI Assistant</h3></div><span class="live">BETA</span></div>
<div class="chatlog" id="chatlog"><div class="bubble bot">Witaj w M-AI. Wybierz państwo z listy i zadaj pytanie o dostępne dane publiczne.</div></div><form id="chatform"><input id="question" placeholder="Zadaj pytanie o wybrany kraj..." required><button>WYŚLIJ ↗</button></form></article></section>
<footer>M-AI <span>Projekt edukacyjny • dane mogą być niepełne lub opóźnione</span><a href="https://data.worldbank.org/" target="_blank" rel="noopener">WORLD BANK DATA ↗</a></footer>
</main></div>
<script>
const $=id=>document.getElementById(id), country=$('country');
const fmt=n=>n==null?'Brak danych':new Intl.NumberFormat('pl-PL',{maximumFractionDigits:0}).format(n);
const money=n=>n==null?'Brak danych':'$'+new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(n);
async function loadCountries(){
 try{
  const response=await fetch('/api/countries'); if(!response.ok)throw Error('countries');
  const rows=await response.json(), previous=country.value||'PL'; country.innerHTML='';
  rows.forEach(item=>{const option=document.createElement('option');option.value=item.code;option.textContent=item.name;country.appendChild(option);});
  country.value=rows.some(item=>item.code===previous)?previous:(rows.some(item=>item.code==='PL')?'PL':rows[0].code);
  $('country-count').textContent='Dostępne państwa i gospodarki: '+rows.length;
 }catch(error){$('country-count').textContent='Nie udało się pobrać listy państw. Sprawdź połączenie.';}
}
function refreshProfile(){let name='';try{name=localStorage.getItem('mai-profile-name')||'';}catch(error){}$('profile-label').textContent=name?'Profil: '+name:'Profil: gość';}
$('profile-toggle').addEventListener('click',()=>{$('profile-panel').style.display='flex';$('profile-input').focus();});
$('profile-cancel').addEventListener('click',()=>{$('profile-panel').style.display='none';});
$('profile-save').addEventListener('click',()=>{const name=$('profile-input').value.trim().slice(0,32);try{if(name)localStorage.setItem('mai-profile-name',name);else localStorage.removeItem('mai-profile-name');}catch(error){}refreshProfile();$('profile-panel').style.display='none';});
refreshProfile();
async function loadCountry(){
 if(!country.value)return;
 $('country-title').textContent=country.options[country.selectedIndex].text;
 try{
  const response=await fetch('/api/country/'+country.value),data=await response.json();if(!response.ok)throw Error('country');
  $('population').textContent=data.population?fmt(data.population.value):'Brak danych';$('population-year').textContent=data.population?'Rok: '+data.population.year:'Brak danych';
  $('gdp').textContent=data.gdp?money(data.gdp.value):'Brak danych';$('gdp-year').textContent=data.gdp?'Rok: '+data.gdp.year:'Brak danych';
  $('defense').textContent=data.defense_share?Number(data.defense_share.value).toFixed(2)+'%':'Brak danych';$('defense-year').textContent=data.defense_share?'Rok: '+data.defense_share.year:'Brak danych';
  $('personnel').textContent=data.personnel?fmt(data.personnel.value):'Brak danych';$('personnel-year').textContent=data.personnel?'Rok: '+data.personnel.year:'Brak danych';
  $('military-spending').textContent=data.reported_spending!=null?money(data.reported_spending):'Brak danych';
  $('military-spending-year').textContent=data.military_expenditure?'Rok: '+data.military_expenditure.year:(data.estimated_spending!=null?'Szacunek z PKB':'Brak danych');
  $('personnel-ratio').textContent=data.personnel_per_1000!=null?Number(data.personnel_per_1000).toFixed(2):'Brak danych';
  $('capital').textContent=data.capital||'Brak danych';$('region').textContent=data.region||'Brak danych';$('income-level').textContent=data.income_level||'Brak danych';
  $('land-area').textContent=data.land_area?fmt(data.land_area.value):'Brak danych';$('land-area-year').textContent=data.land_area?'Rok: '+data.land_area.year:'Brak danych';
  $('spending').textContent=data.reported_spending!=null?money(data.reported_spending):'Brak danych';
 }catch(error){['population','gdp','defense','personnel','military-spending','personnel-ratio','capital','region','income-level','land-area','spending'].forEach(id=>$(id).textContent='Niedostępne');$('population-year').textContent='Sprawdź połączenie';}
}
country.addEventListener('change',loadCountry);
$('chatform').addEventListener('submit',async event=>{event.preventDefault();const message=$('question').value.trim();if(!message)return;$('question').value='';await askAssistant(message);});
async function askAssistant(message){
 addBubble(message,'user');
 try{const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({country:country.value,message})});const data=await response.json();addBubble(data.answer,'bot');}
 catch(error){addBubble('Nie udało się połączyć z serwerem. Sprawdź internet.','bot');}
}
function addBubble(message,who){const element=document.createElement('div');element.className='bubble '+who;element.textContent=message;$('chatlog').appendChild(element);$('chatlog').scrollTop=$('chatlog').scrollHeight;}
loadCountries().then(loadCountry);
</script></body></html>'''


def json_response(handler, payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class MilitaryAIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/api/countries":
            json_response(self, get_countries())
            return
        if parsed.path.startswith("/api/country/"):
            code = parsed.path.rsplit("/", 1)[-1].upper()
            data = country_data(code)
            if data is None:
                json_response(self, {"error": "Nieznane państwo"}, 404)
            else:
                json_response(self, data)
            return
        json_response(self, {"error": "Nie znaleziono strony"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/chat":
            json_response(self, {"error": "Nie znaleziono endpointu"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            json_response(self, {"answer": "Nieprawidłowe dane wysłane do czatu."}, 400)
            return

        code = str(body.get("country", "PL")).upper()
        question = str(body.get("message", "")).strip().lower()
        data = country_data(code)
        if data is None:
            json_response(self, {"answer": "Wybierz państwo z listy."})
            return

        def show(item, suffix=""):
            return "Brak danych w World Bank" if not item else f"{item['value']:,.0f}{suffix} (rok {item['year']})"

        if any(word in question for word in ["pełny", "raport", "wszystkie", "kraj"]):
            ratio = f"{data['personnel_per_1000']:.2f}" if data["personnel_per_1000"] is not None else "brak danych"
            answer = (
                f"RAPORT: {data['name']}\n\n"
                f"Ludność: {show(data['population'])}\n"
                f"PKB: {show(data['gdp'], ' USD')}\n"
                f"Wydatki wojskowe: {show(data['defense_share'], '%')}\n"
                f"Wydatki wojskowe w USD: {show(data['military_expenditure'], ' USD')}\n"
                f"Personel wojskowy: {show(data['personnel'])}\n"
                f"Powierzchnia: {show(data['land_area'], ' km²')}\n"
                f"Stolica: {data['capital']}\nRegion: {data['region']}\n"
                f"Personel na 1000 mieszkańców: {ratio}\n\n"
                "Ogólne obszary obronności: siły lądowe, powietrzne i morskie (jeśli państwo je posiada), "
                "logistyka, łączność, szkolenie, medycyna i wsparcie.\n\n"
                "Źródło danych liczbowych: World Bank API. Lata są podane przy wskaźnikach. "
                "Brakujące wartości nie są zgadywane."
            )
        elif any(word in question for word in ["ludność", "popul", "mieszkań"]):
            answer = f"Ludność kraju {data['name']}: {show(data['population'])}."
        elif any(word in question for word in ["żołnier", "personel", "wojsko", "wojskowych"]):
            answer = f"Personel wojskowy: {show(data['personnel'])}."
        elif any(word in question for word in ["budżet", "wydatk", "pieni", "obron"]):
            answer = f"Wydatki wojskowe: {show(data['military_expenditure'], ' USD')}; udział w PKB: {show(data['defense_share'], '%')}."
        elif any(word in question for word in ["pkb", "gospodar", "ekonom"]):
            answer = f"PKB: {show(data['gdp'], ' USD')}."
        else:
            answer = (
                f"Wybrane państwo: {data['name']}. M-AI prezentuje publiczne dane o ludności, PKB, "
                "wydatkach wojskowych, personelu, powierzchni, stolicy i regionie. "
                "Możesz poprosić o pełny raport albo o jeden z tych wskaźników."
            )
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
