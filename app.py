# MILITARY INTELLIGENCE AI — wersja jednoplikowa
# Uruchom: python military_intelligence_ai.py
# Nie wymaga instalowania dodatkowych bibliotek.
# Następnie otwórz: http://127.0.0.1:8000

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import URLError, HTTPError
import json
import os


COUNTRIES = {
    "PL": "Polska", "US": "Stany Zjednoczone", "GB": "Wielka Brytania",
    "FR": "Francja", "DE": "Niemcy", "JP": "Japonia", "CA": "Kanada",
    "AU": "Australia", "IT": "Włochy", "ES": "Hiszpania",
    "BR": "Brazylia", "IN": "Indie", "KR": "Korea Południowa",
    "TR": "Turcja", "NO": "Norwegia", "SE": "Szwecja"
}

# Wersja edukacyjna: bez katalogu uzbrojenia i jego liczebności.
INDICATORS = {
    "population": "SP.POP.TOTL",
    "gdp": "NY.GDP.MKTP.CD",
    "defense_share": "MS.MIL.XPND.GD.ZS",
    "personnel": "MS.MIL.TOTL.P1"
}

def latest_value(code, indicator):
    url = (
        f"https://api.worldbank.org/v2/country/{code}/indicator/"
        f"{indicator}?" + urlencode({"format": "json", "per_page": 10})
    )
    try:
        with urlopen(url, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if len(payload) > 1 and payload[1]:
            for item in payload[1]:
                if item.get("value") is not None:
                    return {"value": item["value"], "year": item["date"]}
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError):
        pass
    return None

def country_data(code):
    if code not in COUNTRIES:
        return None
    raw = {key: latest_value(code, indicator)
           for key, indicator in INDICATORS.items()}
    gdp = raw["gdp"]["value"] if raw["gdp"] else None
    share = raw["defense_share"]["value"] if raw["defense_share"] else None
    estimated_spending = gdp * share / 100 if gdp and share is not None else None
    return {
        "code": code, "name": COUNTRIES[code],
        "population": raw["population"], "gdp": raw["gdp"],
        "defense_share": raw["defense_share"],
        "personnel": raw["personnel"],
        "estimated_spending": estimated_spending
    }

PAGE = r"""<!DOCTYPE html>
<html lang="pl"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MILITARY INTELLIGENCE AI</title>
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
h1{font-size:22px;margin:7px 0}.status,.live,.tag{font:9px 'DM Mono';letter-spacing:1px;color:var(--mint)}
.hero{margin:27px 0 20px;padding:32px 38px;border:1px solid #24413f;border-radius:12px;background:radial-gradient(ellipse at 80% 20%,#193d3b 0,transparent 45%),linear-gradient(110deg,#122127,#101922);display:flex;justify-content:space-between;align-items:center;min-height:190px}
.hero h2{font-size:35px;line-height:1.2;margin:12px 0}.hero em{font-style:normal;color:var(--mint)}.hero p{color:#9aabb5;font-size:13px;max-width:490px;line-height:1.7}.hero-mark{font:800 43px 'DM Mono';color:#365e5a}.hero-mark span{color:var(--mint)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px}.selector{padding:17px 21px;margin-bottom:27px}.selector h3,.section-head h3,.panel h3{margin:5px 0 0;font-size:17px}
select,input{background:#0b141a;border:1px solid #35504f;color:var(--text);padding:11px 13px;border-radius:6px;font:11px Manrope}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:14px}.stat{padding:18px;min-height:135px}.stat-icon{display:block;color:var(--mint);font-size:20px;margin-bottom:13px}.stat small,.details small{display:block;font:9px 'DM Mono';letter-spacing:1px;color:var(--muted)}.stat strong{display:block;font-size:20px;margin:9px 0 5px;overflow-wrap:anywhere}.muted{color:#71838e;font:10px 'DM Mono'}
.catalog{margin-top:29px}.tools{padding:13px;display:flex;gap:10px;align-items:center;margin:13px 0}.tools input{flex:1;min-width:120px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.item{padding:18px}.itemtop{display:flex;justify-content:space-between;color:var(--mint);font:9px 'DM Mono';letter-spacing:1px}.item h4{font-size:16px;margin:12px 0 4px}.role{font-size:11px;color:#a6b5bd;margin:0 0 14px}
.details{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.details small{font-size:8px;margin-bottom:5px}.details b{font-size:10px;font-weight:600;color:#d4dfe4}.desc,.disclaimer{font-size:10px;line-height:1.7;color:#91a2ac}.disclaimer{margin-top:12px}
.lower{display:grid;grid-template-columns:.8fr 1.2fr;gap:13px;margin-top:25px}.spending,.assistant{padding:21px}.spending strong{display:block;color:var(--mint);font-size:25px;margin:20px 0 9px}.spending p{font-size:11px;color:#9aabb5;line-height:1.7}
.chatlog{height:160px;overflow:auto;padding:14px 0;display:flex;flex-direction:column;gap:9px}.bubble{max-width:90%;padding:10px 12px;border-radius:8px;font-size:11px;line-height:1.6}.bot{background:#19262e;color:#c5d2d9;align-self:flex-start}.user{background:#16463e;color:#e3fff6;align-self:flex-end}
#chatform{display:flex;gap:8px}#question{flex:1;min-width:0}button{background:var(--mint);border:0;border-radius:6px;padding:0 15px;font:10px 'DM Mono';font-weight:bold;color:#07130f;cursor:pointer}
footer{border-top:1px solid var(--line);margin-top:28px;padding:17px 0;color:var(--muted);font:9px 'DM Mono'}footer span{margin-left:auto;margin-right:18px}footer a{color:var(--mint);text-decoration:none}
@media(max-width:900px){.shell{grid-template-columns:1fr}.sidebar{display:none}.stats{grid-template-columns:repeat(2,1fr)}.lower{grid-template-columns:1fr}}
@media(max-width:600px){main{padding:20px 4%}.hero{padding:22px}.hero h2{font-size:27px}.hero-mark{font-size:28px}.selector{align-items:flex-start;flex-direction:column;gap:12px}.selector select{width:100%}.grid{grid-template-columns:1fr}.tools{flex-wrap:wrap}.tools select,.tools input{width:100%}.live,.status{display:none}footer{flex-wrap:wrap;gap:8px}footer span{margin:0}}

.modal-backdrop{position:fixed;inset:0;background:rgba(2,7,10,.88);display:flex;align-items:center;justify-content:center;z-index:20;padding:18px}
.modal{width:min(520px,100%);background:#101922;border:1px solid #35504f;border-radius:14px;padding:26px;box-shadow:0 20px 80px #0009}
.modal h2{margin:10px 0;font-size:25px}.modal p{color:#9aabb5;font-size:12px;line-height:1.7}.modal select{width:100%;margin:12px 0}.modal button{padding:13px 18px;width:100%;margin-top:5px}
</style></head><body>
<div class="modal-backdrop" id="country-modal"><div class="modal"><div class="eyebrow">MI / AI • COUNTRY EXPLORER</div><h2>O jakim kraju chcesz wiedzieć?</h2><p>Wybierz państwo, a asystent przygotuje raport z dostępnych publicznych danych i wskaże rok ich publikacji.</p><select id="start-country"><option value="PL">Polska</option><option value="US">Stany Zjednoczone</option><option value="GB">Wielka Brytania</option><option value="FR">Francja</option><option value="DE">Niemcy</option><option value="JP">Japonia</option><option value="CA">Kanada</option><option value="AU">Australia</option><option value="IT">Włochy</option><option value="ES">Hiszpania</option><option value="BR">Brazylia</option><option value="IN">Indie</option><option value="KR">Korea Południowa</option><option value="TR">Turcja</option><option value="NO">Norwegia</option><option value="SE">Szwecja</option></select><button id="start-button">POKAŻ RAPORT ↗</button></div></div>
<div class="shell">
<aside class="sidebar"><div class="brand">◈ <b>MI / AI</b><small>COUNTRY INTELLIGENCE</small></div>
<div class="side-label">NAWIGACJA</div><a class="nav active" href="#top">▦ &nbsp; Panel główny</a><a class="nav" href="#overview">◎ &nbsp; Profil państwa</a><a class="nav" href="#assistant">✳ &nbsp; Asystent AI</a>
<div class="note">● SYSTEM ONLINE<small>Dane publiczne • projekt edukacyjny</small></div></aside>
<main id="top"><header class="topbar"><div><div class="eyebrow">CENTRUM ANALIZ / PAŃSTWA</div><h1>Country Intelligence</h1></div><div class="status">● INTERFEJS GOTOWY</div></header>
<section class="hero"><div><div class="eyebrow">GLOBAL COUNTRY EXPLORER</div><h2>Analizuj państwa.<br><em>Odkrywaj dane.</em></h2><p>Publiczne dane o ludności, gospodarce, wydatkach obronnych i ogólnej strukturze sił zbrojnych.</p></div><div class="hero-mark">MI<span>◈</span>AI</div></section>
<section class="selector panel"><div><div class="eyebrow">OBSZAR ANALIZY</div><h3>Wybierz państwo</h3></div><select id="country"><option value="PL" selected>Polska</option>
<option value="US">Stany Zjednoczone</option>
<option value="GB">Wielka Brytania</option>
<option value="FR">Francja</option>
<option value="DE">Niemcy</option>
<option value="JP">Japonia</option>
<option value="CA">Kanada</option>
<option value="AU">Australia</option>
<option value="IT">Włochy</option>
<option value="ES">Hiszpania</option>
<option value="BR">Brazylia</option>
<option value="IN">Indie</option>
<option value="KR">Korea Południowa</option>
<option value="TR">Turcja</option>
<option value="NO">Norwegia</option>
<option value="SE">Szwecja</option></select></section>
<section id="overview"><div class="section-head"><div><div class="eyebrow">PUBLIC DATA OVERVIEW</div><h3 id="country-title">Polska</h3></div><span class="live">● WORLD BANK</span></div>
<div class="stats">
<article class="stat panel"><span class="stat-icon">◎</span><small>POPULACJA</small><strong id="population">—</strong><span class="muted" id="population-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">$</span><small>PKB (USD)</small><strong id="gdp">—</strong><span class="muted" id="gdp-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">▤</span><small>WYDATKI OBRONNE / PKB</small><strong id="defense">—</strong><span class="muted" id="defense-year">Ładowanie</span></article>
<article class="stat panel"><span class="stat-icon">♙</span><small>PERSONEL WOJSKOWY</small><strong id="personnel">—</strong><span class="muted" id="personnel-year">Ładowanie</span></article></div></section>
<section class="panel" style="padding:20px;margin-top:24px"><div class="eyebrow">PROFIL PAŃSTWA</div><h3>Co znajdziesz w raporcie?</h3><p class="desc">Ludność, PKB, wydatki obronne, szacunkowa liczba personelu wojskowego oraz ogólne informacje o strukturze sił zbrojnych. Dane mają podany rok i źródło.</p><p class="disclaimer">Wskaźniki pochodzą z publicznych baz danych. Wydatki obronne nie oznaczają wartości posiadanego sprzętu. Strona nie przedstawia inwentarzy uzbrojenia ani szczegółów operacyjnych.</p></section>
<section class="lower"><article class="panel spending"><div class="eyebrow">PUBLIC INDICATOR</div><h3>Szacunkowe wydatki obronne</h3><strong id="spending">—</strong><p>Szacunek wyliczony z udziału wydatków wojskowych w PKB. To nie jest wartość całego posiadanego sprzętu.</p></article>
<article class="panel assistant" id="assistant"><div class="assistant-title"><div><div class="eyebrow">INTERFEJS KONWERSACYJNY</div><h3>✳ Intelligence Assistant</h3></div><span class="live">BETA</span></div>
<div class="chatlog" id="chatlog"><div class="bubble bot">Witaj! Wybierz kraj w okienku, a przygotuję raport z dostępnych danych publicznych.</div></div><form id="chatform"><input id="question" placeholder="Zadaj pytanie o wybrany kraj..." required><button>WYŚLIJ ↗</button></form></article></section>
<footer>MI / AI <span>Projekt edukacyjny • dane mogą być niepełne lub opóźnione</span><a href="https://data.worldbank.org/" target="_blank">WORLD BANK DATA ↗</a></footer>
</main></div>
<script>
const $=id=>document.getElementById(id), country=$('country');
const fmt=n=>n==null?'Brak danych':new Intl.NumberFormat('pl-PL',{maximumFractionDigits:0}).format(n);
const money=n=>n==null?'Brak danych':'$'+new Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(n);
function safe(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function loadCountry(){
 $('country-title').textContent=country.options[country.selectedIndex].text;
 try{const r=await fetch('/api/country/'+country.value),d=await r.json();if(!r.ok)throw Error();
 $('population').textContent=d.population?fmt(d.population.value):'Brak danych';$('population-year').textContent=d.population?'Rok: '+d.population.year:'Brak danych';
 $('gdp').textContent=d.gdp?money(d.gdp.value):'Brak danych';$('gdp-year').textContent=d.gdp?'Rok: '+d.gdp.year:'Brak danych';
 $('defense').textContent=d.defense_share?Number(d.defense_share.value).toFixed(2)+'%':'Brak danych';$('defense-year').textContent=d.defense_share?'Rok: '+d.defense_share.year:'Brak danych';
 $('personnel').textContent=d.personnel?fmt(d.personnel.value):'Brak danych';$('personnel-year').textContent=d.personnel?'Rok: '+d.personnel.year:'Brak danych';$('spending').textContent=money(d.estimated_spending);
 }catch(e){['population','gdp','defense','personnel','spending'].forEach(id=>$(id).textContent='Niedostępne');$('population-year').textContent='Sprawdź internet';}
}
country.addEventListener('change',loadCountry);
$('start-button').addEventListener('click',async()=>{
 country.value=$('start-country').value;
 $('country-modal').style.display='none';
 await loadCountry();
 await askAssistant('Przygotuj pełny raport o tym kraju.');
});
$('chatform').addEventListener('submit',async e=>{e.preventDefault();const msg=$('question').value.trim();if(!msg)return;$('question').value='';await askAssistant(msg);});
async function askAssistant(msg){
 addBubble(msg,'user');
 try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({country:country.value,message:msg})});const d=await r.json();addBubble(d.answer,'bot');}
 catch(e){addBubble('Nie udało się połączyć z serwerem. Sprawdź internet i uruchom serwer ponownie.','bot');}
}
function addBubble(t,who){const el=document.createElement('div');el.className='bubble '+who;el.textContent=t;$('chatlog').appendChild(el);$('chatlog').scrollTop=$('chatlog').scrollHeight;}
loadCountry();
</script></body></html>"""


def json_response(handler, payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()
    handler.wfile.write(body)

class MilitaryAIHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # Required method name from BaseHTTPRequestHandler
        parsed = urlparse(self.path)
        if parsed.path == "/":
            html = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path.startswith("/api/country/"):
            code = parsed.path.rsplit("/", 1)[-1].upper()
            data = country_data(code)
            if not data:
                json_response(self, {"error": "Nieznany kraj"}, 404)
            else:
                json_response(self, data)
            return

        json_response(self, {"error": "Nie znaleziono strony"}, 404)

    def do_POST(self):  # Required method name from BaseHTTPRequestHandler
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
        if not data:
            json_response(self, {"answer": "Wybierz kraj z listy."})
            return

        def show(item, suffix=""):
            if not item:
                return "Brak najnowszej wartości w bazie World Bank"
            return f"{item['value']:,.0f}{suffix} (rok {item['year']})"

        if any(w in question for w in ["pełny", "raport", "wszystkie", "kraj"]):
            spending = (f"{data['estimated_spending']:,.0f} USD" if data["estimated_spending"] is not None else "brak wyliczenia")
            answer = (
                f"RAPORT: {data['name']}\n\n"
                f"Ludność: {show(data['population'])}\n"
                f"PKB: {show(data['gdp'], ' USD')}\n"
                f"Wydatki wojskowe: {show(data['defense_share'], '%')}\n"
                f"Szacowane wydatki wojskowe: {spending}\n"
                f"Personel wojskowy: {show(data['personnel'])}\n\n"
                "Struktura sił zbrojnych (ogólnie): siły lądowe, powietrzne i morskie; "
                "w zależności od państwa także obrona terytorialna, cyberbezpieczeństwo, "
                "logistyka i służby wsparcia. Jednostki specjalistyczne mogą zajmować się "
                "ratownictwem, rozpoznaniem, ochroną infrastruktury i reagowaniem kryzysowym.\n\n"
                "Źródło wskaźników: World Bank API. Lata są podane przy każdej wartości. "
                "Szacowane wydatki to PKB × udział wydatków wojskowych, a nie wartość sprzętu. "
                "Dane o personelu mogą być niepełne lub publikowane z opóźnieniem."
            )
        elif any(w in question for w in ["ludność", "popul", "mieszkań"]):
            answer = f"Ludność kraju {data['name']}: {show(data['population'])}."
        elif any(w in question for w in ["żołnier", "personel", "wojsko", "wojskowych"]):
            answer = f"Personel wojskowy: {show(data['personnel'])}."
        elif any(w in question for w in ["budżet", "wydatk", "pieni", "obron"]):
            amount = (f"{data['estimated_spending']:,.0f} USD" if data['estimated_spending'] is not None else "brak wyliczenia")
            answer = f"Wydatki wojskowe: {show(data['defense_share'], '%')}; szacunkowo {amount}. To nie jest wartość sprzętu."
        elif any(w in question for w in ["pkb", "gospodar", "ekonom"]):
            answer = f"PKB: {show(data['gdp'], ' USD')}."
        else:
            answer = f"Wybrany kraj: {data['name']}. Możesz poprosić o pełny raport, ludność, PKB, wydatki obronne lub liczbę personelu wojskowego."
        json_response(self, {"answer": answer})

    def log_message(self, log_format, *args):
        # Keep the terminal output concise. The method name is required by BaseHTTPRequestHandler.
        print("[MI/AI]", log_format % args)

if __name__ == "__main__":
    print("\\nMILITARY INTELLIGENCE AI uruchomione: http://127.0.0.1:8000")
    print("Zatrzymanie serwera: Ctrl+C\\n")
    host = "0.0.0.0"  # hosting platforms must be able to reach the server
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), MilitaryAIHandler)  # type: ignore[arg-type]
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nZamykanie serwera...")
    finally:
        server.server_close()
