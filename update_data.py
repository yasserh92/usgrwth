import base64, io, json, os, re, threading, time, webbrowser, hashlib
from concurrent.futures import ThreadPoolExecutor
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.environ.get("APPDATA", HERE), "USGRWTH-Treemap")
CACHE = os.path.join(DATA_DIR, "cache.json")
URL = "https://etfs.lunate.com/en/etf-detail/USGRWTH?section=holdings"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

# اسم الشركة | الرمز | موقع الشركة (للوغو) | لون العلامة | القطاع
COMPANIES = """
nvidia|NVDA|nvidia.com|#5a8a1e|تقنية
microsoft|MSFT|microsoft.com|#1f6fb5|تقنية
apple|AAPL|apple.com|#4b5058|تقنية
alphabet|GOOGL|abc.xyz|#3b6fd0|اتصالات وإعلام
meta|META|meta.com|#1f5fc4|اتصالات وإعلام
amazon|AMZN|amazon.com|#c77a1a|استهلاكي
broadcom|AVGO|broadcom.com|#b32a2a|تقنية
tesla|TSLA|tesla.com|#b3202c|سيارات
eli lilly|LLY|lilly.com|#b3262e|رعاية صحية
netflix|NFLX|netflix.com|#a3151d|اتصالات وإعلام
visa|V|visa.com|#1d3f8f|مالية
mastercard|MA|mastercard.com|#c4412b|مالية
johnson|JNJ|jnj.com|#b8262c|رعاية صحية
cisco|CSCO|cisco.com|#1b6c9c|تقنية
abbvie|ABBV|abbvie.com|#3a3f8f|رعاية صحية
palantir|PLTR|palantir.com|#3d4350|تقنية
procter|PG|pg.com|#2a5da8|سلع أساسية
chevron|CVX|chevron.com|#1f5fa8|طاقة
exxon|XOM|exxonmobil.com|#b3262e|طاقة
coca-cola|KO|coca-colacompany.com|#b3202c|سلع أساسية
pepsi|PEP|pepsico.com|#24509c|سلع أساسية
merck|MRK|merck.com|#1c7c78|رعاية صحية
home depot|HD|homedepot.com|#c2571a|استهلاكي
unitedhealth|UNH|uhg.com|#2b5fa3|رعاية صحية
intel|INTC|intel.com|#1a69b0|تقنية
rtx|RTX|rtx.com|#8a2a2e|صناعة ودفاع
applied materials|AMAT|appliedmaterials.com|#a62a3a|تقنية
lam research|LRCX|lamresearch.com|#b03a2a|تقنية
oracle|ORCL|oracle.com|#b0322a|تقنية
advanced micro|AMD|amd.com|#2f7a52|تقنية
qualcomm|QCOM|qualcomm.com|#2a4fa0|تقنية
texas instruments|TXN|ti.com|#b0322a|تقنية
micron|MU|micron.com|#1f6fb5|تقنية
adobe|ADBE|adobe.com|#b3262e|تقنية
salesforce|CRM|salesforce.com|#1f7fb8|تقنية
servicenow|NOW|servicenow.com|#2f7a52|تقنية
intuit|INTU|intuit.com|#2a5fa8|تقنية
kla|KLAC|kla.com|#3a5f9a|تقنية
amgen|AMGN|amgen.com|#2a5da8|رعاية صحية
abbott|ABT|abbott.com|#2a5da8|رعاية صحية
thermo fisher|TMO|thermofisher.com|#b3402a|رعاية صحية
danaher|DHR|danaher.com|#2a5da8|رعاية صحية
intuitive surgical|ISRG|intuitive.com|#c28a1a|رعاية صحية
stryker|SYK|stryker.com|#c2a21a|رعاية صحية
medtronic|MDT|medtronic.com|#1f5fa8|رعاية صحية
caterpillar|CAT|caterpillar.com|#c2961a|صناعة ودفاع
honeywell|HON|honeywell.com|#b3262e|صناعة ودفاع
ge aerospace|GE|geaerospace.com|#2a5fa8|صناعة ودفاع
general electric|GE|ge.com|#2a5fa8|صناعة ودفاع
boeing|BA|boeing.com|#2a5da8|صناعة ودفاع
lockheed|LMT|lockheedmartin.com|#2a4f8f|صناعة ودفاع
deere|DE|deere.com|#3f7a2a|صناعة ودفاع
union pacific|UNP|up.com|#2a4f8f|صناعة ودفاع
costco|COST|costco.com|#b3262e|سلع أساسية
walmart|WMT|walmart.com|#2a6fb5|سلع أساسية
nike|NKE|nike.com|#4b5058|استهلاكي
lowe|LOW|lowes.com|#1f5fa8|استهلاكي
booking|BKNG|booking.com|#2a4f9a|استهلاكي
uber|UBER|uber.com|#3d4350|صناعة ودفاع
linde|LIN|linde.com|#2a5da8|مواد أساسية
conocophillips|COP|conocophillips.com|#b3262e|طاقة
cadence|CDNS|cadence.com|#2a6f8f|تقنية
synopsys|SNPS|synopsys.com|#6a3f9a|تقنية
arista|ANET|arista.com|#2a6f8f|تقنية
analog devices|ADI|analog.com|#2a5da8|تقنية
""".strip().splitlines()
MAP = {}
for ln in COMPANIES:
    k, t, d, c, s = ln.split("|")
    MAP[k] = dict(ticker=t, domain=d, color=c, sector=s)


LOGO_URLS = {
    "AAPL": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/31/Apple_logo_white.svg/1920px-Apple_logo_white.svg.png",
    "NVDA": "https://research.nvidia.com/labs/sil/brand/assets/nvidia-logo-white.png",
    "AVGO": "https://worldbroadbandassociation.com/wp-content/uploads/2024/01/broadcom-logos-white-cards-1.png",
    "META": "https://cdn.jsdelivr.net/npm/@lobehub/icons-static-png@latest/dark/meta.png",
    "MU": "https://cdn.freebiesupply.com/logos/large/2x/micron-logo-black-and-white.png",
    "AMD": "https://cdn.freebiesupply.com/logos/large/2x/amd-4-logo-black-and-white.png",
    "TSLA": "https://pngimg.com/uploads/tesla_logo/tesla_logo_PNG18.png",
    "LLY": "https://cdn.freebiesupply.com/logos/large/2x/lilly-1-logo-black-and-white.png",
    "V": "https://upload.wikimedia.org/wikipedia/commons/1/10/Visa_White.png",
    "JNJ": "https://cdn.freebiesupply.com/logos/large/2x/johnson-johnson-logo-png-transparent.png",
    "XOM": "https://cdn.freebiesupply.com/logos/large/2x/exxon-mobil-1-logo-black-and-white.png",
    "CSCO": "https://upload.wikimedia.org/wikipedia/commons/c/cf/Cisco_logo-1000px.png",
    "PG": "https://cdn.freebiesupply.com/logos/large/2x/procter-gamble-1-logo-black-and-white.png",
    "KO": "https://upload.wikimedia.org/wikipedia/commons/d/dd/Coca-Cola_logo_white.png",
    "ABBV": "https://images.icon-icons.com/3911/PNG/512/abbvie_logo_icon_247737.png",
    "PLTR": "https://cdn.prod.website-files.com/635154aa7d0a29a9ed041ba2/635154aa7d0a2991bf042079_Palantir.png",
    "ORCL": "https://cdn.prod.website-files.com/65c0bf877e0fbdc622b5611c/681bc5f043bfab2a9abd1050_oracle-6-logo-black-and-white.png",
    "LRCX": "https://www.imecitf.com/lam-research-logo-white.3BCc8JjR5X2L7duMlAeOPh7Q2ti.png",
    "RTX": "https://cdn.phenompeople.com/CareerConnectResources/RAYTGLOBAL/images/RTX_Logo_White_RGB-1688548021308.png",
    "HD": "https://cdn.freebiesupply.com/logos/large/2x/the-home-depot-logo-svg-vector.svg",
    "MRK": "https://cdn.freebiesupply.com/logos/large/2x/merck-logo-black-and-white.png",
    "AMZN": "https://www.nicepng.com/png/full/197-1974819_amazon-logo-white-transparent.png",
    "AMAT": "https://cdn.freebiesupply.com/logos/large/2x/applied-materials-logo-black-and-white.png",
    "INTC": "https://cdn.mos.cms.futurecdn.net/MKBZhC5Dz7u76BeTtkgW3a.jpg",
    "GOOGL": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c1/Google_%22G%22_logo.svg/3840px-Google_%22G%22_logo.svg.png",
    "GOOG": "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c1/Google_%22G%22_logo.svg/3840px-Google_%22G%22_logo.svg.png",
    "CASH": "https://uxwing.com/wp-content/themes/uxwing/download/banking-finance/cash-icon.png",
}


def to_white(raw):
    """يحوّل اللوغو إلى أبيض على خلفية شفافة. إن كان شكلاً مصمتاً (مربع ملون بخلفية) يُبقيه كما هو"""
    from PIL import Image, ImageChops
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    im.thumbnail((360, 360))
    a = im.getchannel("A")
    keep = False
    if a.getextrema()[0] > 250:  # لا شفافية: نستخرج الشكل بالفرق عن لون الخلفية
        rgb = im.convert("RGB")
        bg = rgb.getpixel((0, 0))
        diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg)).convert("L")
        mask = diff.point(lambda v: 0 if v < 30 else min(255, v * 4))
        h = mask.histogram()
        if sum(h[128:]) > 0.55 * rgb.size[0] * rgb.size[1]:
            buf = io.BytesIO()
            rgb.save(buf, "PNG")
            return buf.getvalue(), rgb.size[0] / rgb.size[1], True
    else:
        mask = a
    box = mask.getbbox()
    if not box:
        raise ValueError("empty logo")
    mask = mask.crop(box)
    out = Image.new("RGBA", mask.size, (255, 255, 255, 0))
    out.putalpha(mask)
    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue(), mask.size[0] / mask.size[1], keep


def white_logo(t, wl):
    url = LOGO_URLS.get(t)
    if not url:
        return {}
    c = wl.get(t)
    if not (c and c.get("url") == url and c.get("data")):
        try:
            r = requests.get(url, headers=UA, timeout=25)
            r.raise_for_status()
            if url.lower().endswith(".svg") or b"<svg" in r.content[:800].lower():
                m = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', r.content.decode("utf-8", "ignore"))
                a = float(m.group(1)) / float(m.group(2)) if m else 2.5
                c = dict(url=url, a=a, svg=True,
                         data="data:image/svg+xml;base64," + base64.b64encode(r.content).decode())
            else:
                png, a, keep = to_white(r.content)
                c = dict(url=url, a=a, svg=keep, data="data:image/png;base64," + base64.b64encode(png).decode())
            wl[t] = c
        except Exception:
            return {}
    return dict(wlogo=c["data"], wa=c["a"], wsvg=c.get("svg", False))


def norm(s):
    return re.sub(r"[^a-z0-9\- ]", "", s.lower()).strip()


def match(name):
    k = norm(name)
    if k.startswith(("alphabet", "google")):
        is_c = bool(re.search(r"(\bc$|class c|\bgoog$)", k))
        v = dict(MAP["alphabet"])
        v["ticker"] = "GOOG" if is_c else "GOOGL"
        return v
    for key, v in MAP.items():
        if k.startswith(key) or key in k:
            return dict(v)
    return None


def fetch_holdings():
    """يفتح الصفحة بمتصفح Edge ويقرأ عناصر ul#HoldingsTopHoldings"""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA["User-Agent"], locale="en-US", viewport={"width": 1400, "height": 900})
        pg = ctx.new_page()
        pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        try:
            pg.wait_for_selector("#HoldingsTopHoldings li", timeout=60000)
        except Exception:
            pg.screenshot(path="debug.png")
            open("debug.html", "w", encoding="utf-8").write(pg.content())
            raise
        pg.wait_for_timeout(1500)
        for txt in ("view all", "show all", "show more", "load more"):
            btn = pg.locator(f"button:text-matches('{txt}', 'i'), a:text-matches('{txt}', 'i')")
            if btn.count():
                try:
                    btn.first.click(timeout=2000)
                    pg.wait_for_timeout(1000)
                except Exception:
                    pass
        raw = pg.eval_on_selector_all(
            "#HoldingsTopHoldings li",
            "els => els.map(e => [e.querySelector('span')?.innerText, e.querySelector('b')?.innerText])")
        b.close()
    rows = []
    for name, pct in raw:
        m = re.search(r"[\d.]+", pct or "")
        if name and m:
            rows.append(dict(name=name.strip(), weight=float(m.group())))
    if not rows:
        raise RuntimeError("no holdings found")
    return rows


def yahoo_search(name):
    try:
        r = requests.get("https://query2.finance.yahoo.com/v1/finance/search",
                         params=dict(q=name, quotesCount=1, newsCount=0), headers=UA, timeout=15).json()
        q = r["quotes"][0]
        return dict(ticker=q["symbol"], sector=q.get("sectorDisp", ""))
    except Exception:
        return {}


def yahoo_quote(t):
    try:
        m = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}",
                         params=dict(range="1d", interval="1d"), headers=UA, timeout=15
                         ).json()["chart"]["result"][0]["meta"]
        price, prev = m.get("regularMarketPrice"), m.get("chartPreviousClose")
        chg = (price / prev - 1) * 100 if price and prev else None
        return dict(price=price, change=chg, hi=m.get("fiftyTwoWeekHigh"),
                    lo=m.get("fiftyTwoWeekLow"), currency=m.get("currency", "USD"))
    except Exception:
        return {}


def get_logo(domain, logos):
    if not domain:
        return None
    if domain in logos:
        return logos[domain]
    for u in (f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
              f"https://icons.duckduckgo.com/ip3/{domain}.ico"):
        try:
            r = requests.get(u, headers=UA, timeout=15)
            if r.ok and len(r.content) > 300:
                logos[domain] = "data:image/png;base64," + base64.b64encode(r.content).decode()
                return logos[domain]
        except Exception:
            pass
    return None


def build(rows, cache):
    logos = cache.setdefault("logos", {})
    wlogos = cache.setdefault("wlogos", {})
    old = {r["name"]: r for r in cache.get("rows", [])}

    def one(r):
        name = r["name"]
        if norm(name) in ("cash", "cash and other"):
            r.update(ticker="CASH", color="#4a525e", sector="نقد", logo=None, is_cash=True)
            r.update(white_logo("CASH", wlogos))
            return r
        info = match(name) or {}
        if not info:
            s = yahoo_search(name)
            h = int(hashlib.md5(name.encode()).hexdigest(), 16) % 360
            info = dict(ticker=s.get("ticker", "—"), sector=s.get("sector", ""),
                        color=f"hsl({h},38%,34%)", domain=None)
        r.update(info)
        r["logo"] = get_logo(info.get("domain"), logos) or old.get(name, {}).get("logo")
        r.update(white_logo(r["ticker"], wlogos))
        if not r.get("wlogo"):
            o = old.get(name, {})
            if o.get("wlogo"):
                r.update(wlogo=o["wlogo"], wa=o.get("wa", 1), wsvg=o.get("wsvg", False))
        q = yahoo_quote(r["ticker"]) if r["ticker"] != "—" else {}
        r.update(q or {k: old.get(name, {}).get(k) for k in ("price", "change", "hi", "lo", "currency")})
        r["url"] = f"https://finance.yahoo.com/quote/{r['ticker']}"
        return r

    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(one, rows))



if __name__ == "__main__":
    import sys
    prev = {}
    try:
        with open("data.json", encoding="utf-8") as f:
            prev = json.load(f)
    except Exception:
        pass
    try:
        rows = build(fetch_holdings(), {"rows": prev.get("rows", [])})
    except Exception as e:
        print("FAILED:", e)
        sys.exit(1)
    now = time.gmtime()
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(dict(rows=rows, iso=time.strftime("%Y-%m-%dT%H:%M:%SZ", now)), f,
                  ensure_ascii=False, separators=(",", ":"))
    print("rows:", len(rows))
