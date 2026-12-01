#!/usr/bin/env python3
"""Build the Lanka Auto Mart website.

Sources (edit these):
    src/site.json      business details: phone, WhatsApp, address, ...
    src/stock.csv      the three wheelers for sale (one row each)
    src/pages/*.html   pages, wrapped in src/partials/layout.html
    src/vehicle.html   template for each vehicle's own page

Output (don't edit; regenerated):
    *.html             the pages
    vehicles/*.html    one page per vehicle in stock.csv

Inside a page or partial:
    <!-- @include name -->   inserts src/partials/name.html
    {{ key }}                inserts a value (page metadata, site.json, generated lists)

Usage:
    python3 tools/build.py          build everything
    python3 tools/build.py --check  exit 1 if the generated pages are out of date
"""
import csv
import hashlib
import html
import json
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
META_RE = re.compile(r"\A\s*<!--(.*?)-->\s*", re.S)
INCLUDE_RE = re.compile(r"<!--\s*@include\s+([\w-]+)\s*-->")
VAR_RE = re.compile(r"\{\{\s*([\w-]+)\s*\}\}")
NAV_RE = re.compile(r'data-nav="([\w-]+)"')

PARTIALS = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))

# Fingerprint of the stylesheet and script, appended to their URLs so a new
# deploy is never mixed with copies cached by browsers.
ASSET_VERSION = hashlib.sha1(
    b"".join((ROOT / f).read_bytes() for f in ("assets/css/style.css", "assets/js/main.js"))
).hexdigest()[:10]

# Body colours for the three-wheeler illustration (used when a vehicle has no photos yet)
COLOURS = {
    "blue": "#1f5fbf", "red": "#d23a2a", "green": "#1d8a4e", "black": "#2a2d35", "yellow": "#f2b200",
    "maroon": "#7d1f2e", "white": "#e9ecf1", "silver": "#aeb5c1", "orange": "#ef7a1a", "grey": "#6b7280",
    "gray": "#6b7280", "brown": "#7a4b2a", "purple": "#5b3a9b", "pink": "#d9548f",
}
STATUS = {
    "available": ("Available", "விற்பனைக்கு உள்ளது"),
    "reserved": ("Reserved", "முன்பதிவு செய்யப்பட்டது"),
    "sold": ("Sold", "விற்கப்பட்டது"),
}

esc = html.escape


def rupees(n):
    return f"Rs. {n:,}"


def monthly(price, down=0.30, months=36, rate=0.15):
    """Flat-rate leasing estimate, matching the calculator's defaults."""
    financed = price * (1 - down)
    return round((financed + financed * rate * months / 12) / months)


def lakhs(n):
    value = n / 100000
    return f"{value:.2f}".rstrip("0").rstrip(".") + " lakhs"


def load_stock():
    rows = []
    with open(SRC / "stock.csv", newline="", encoding="utf-8-sig") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            if not row.get("id"):
                continue
            try:
                v = {
                    "id": row["id"],
                    "slug": re.sub(r"[^a-z0-9]+", "-", row["id"].lower()).strip("-"),
                    "status": (row.get("status") or "available").lower(),
                    "featured": (row.get("featured") or "").lower() in ("yes", "y", "true", "1"),
                    "brand": row["brand"],
                    "model": row["model"],
                    "year": int(row["year"]),
                    "registered": int(row["registered"]) if row.get("registered") else None,
                    "engine": row.get("engine", ""),
                    "km": int(row["mileage_km"]) if row.get("mileage_km") else None,
                    "owners": int(row["owners"]) if row.get("owners") else None,
                    "colour": row.get("colour", ""),
                    "price": int(row["price_lkr"]),
                    "photos": [p.strip() for p in row.get("photos", "").split(";") if p.strip()],
                    "highlights": [h.strip() for h in row.get("highlights", "").split(";") if h.strip()],
                    "notes": row.get("notes", ""),
                }
            except (KeyError, ValueError) as err:
                raise SystemExit(f"stock.csv line {i}: {err!r}. Check the year, mileage, owners and price columns.")
            if v["status"] not in STATUS:
                raise SystemExit(f"stock.csv line {i}: status must be available, reserved or sold")
            for p in v["photos"]:
                if not (ROOT / "assets/img/stock" / p).exists():
                    raise SystemExit(f"stock.csv line {i}: photo assets/img/stock/{p} not found")
            v["title"] = f"{v['brand']} {v['model']}"
            v["full_title"] = f"{v['year']} {v['title']}"
            rows.append(v)
    # Available first, then reserved, then sold; newest first within each.
    order = {"available": 0, "reserved": 1, "sold": 2}
    rows.sort(key=lambda v: (order[v["status"]], -v["year"], v["price"]))
    return rows


# ---------------------------------------------------------------- contact links

def wa_link(text):
    number = re.sub(r"\D", "", SITE.get("whatsapp", ""))
    q = urllib.parse.quote(text)
    return f"https://wa.me/{number}?text={q}" if number else f"https://wa.me/?text={q}"


def call_link(base):
    number = re.sub(r"[^\d+]", "", SITE.get("phone", ""))
    return f"tel:{number}" if number else f"{base}contact.html"


# ---------------------------------------------------------------- vehicle markup

def illustration(v, cls="tuk"):
    colour = COLOURS.get(v["colour"].lower(), "#1f5fbf")
    return (
        f'<svg class="{cls}" viewBox="0 0 400 260" style="--body:{colour}" role="img" '
        f'aria-label="{esc(v["colour"])} {esc(v["title"])}">'
        '<use href="#tuk"/>'
        '<use class="tuk-wheel" href="#tuk-wheel" x="86" y="174" width="64" height="64"/>'
        '<use class="tuk-wheel" href="#tuk-wheel" x="291" y="179" width="56" height="56"/>'
        "</svg>"
    )


def media(v, base, eager=False):
    if v["photos"]:
        loading = "eager" if eager else "lazy"
        return (f'<img src="{base}assets/img/stock/{esc(v["photos"][0])}" alt="{esc(v["full_title"])}, '
                f'{esc(v["colour"])}" loading="{loading}">')
    return illustration(v)


def badge(v):
    en, ta = STATUS[v["status"]]
    return f'<span class="badge badge--{v["status"]}">{en}<small lang="ta">{ta}</small></span>'


def card(v, base):
    km = f'{v["km"]:,} km' if v["km"] is not None else "—"
    search = " ".join([v["id"], v["brand"], v["model"], v["colour"], str(v["year"]), v["engine"]]).lower()
    return f"""<article class="v-card{' is-sold' if v['status'] == 'sold' else ''}" data-brand="{esc(v['brand'])}" data-year="{v['year']}" data-price="{v['price']}" data-km="{v['km'] or 0}" data-status="{v['status']}" data-stroke="{'2' if '2-stroke' in v['engine'].lower() else '4'}" data-search="{esc(search)}">
  <a class="v-card-link" href="{base}vehicles/{v['slug']}.html" aria-label="{esc(v['full_title'])}, {esc(v['colour'])}, {rupees(v['price'])}"></a>
  <div class="v-media">{media(v, base)}{badge(v)}<span class="v-id">{esc(v['id'])}</span></div>
  <div class="v-body">
    <p class="v-year">{v['year']} · {esc(v['colour'])}</p>
    <h3 class="v-title">{esc(v['title'])}</h3>
    <ul class="v-specs"><li>{km}</li><li>{esc(v['engine'])}</li><li>{v['owners'] or '—'} owner{'s' if v['owners'] != 1 else ''}</li></ul>
    <p class="v-price"><strong>{rupees(v['price'])}</strong><span>{lakhs(v['price'])}</span></p>
  </div>
</article>"""


def cards(vs, base):
    return "\n".join(card(v, base) for v in vs)


# ---------------------------------------------------------------- pages

def expand_includes(text, depth=0):
    if depth > 8:
        raise RuntimeError("Include nesting too deep")
    if not INCLUDE_RE.search(text):
        return text
    return expand_includes(INCLUDE_RE.sub(lambda m: PARTIALS[m.group(1)], text), depth + 1)


def render_vars(text, ctx, source):
    def sub(m):
        key = m.group(1)
        if key not in ctx:
            raise KeyError(f"{source}: unknown variable {{{{ {key} }}}}")
        return str(ctx[key])
    return VAR_RE.sub(sub, text)


def parse_meta(raw, name):
    meta = {}
    m = META_RE.match(raw)
    if m:
        for line in m.group(1).strip().splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
        raw = raw[m.end():]
    for required in ("title", "description"):
        if required not in meta:
            raise KeyError(f"{name}: missing '{required}' in the metadata comment")
    return meta, raw


def base_context(stock, base):
    available = [v for v in stock if v["status"] == "available"]
    brands = sorted({v["brand"] for v in stock})
    featured = [v for v in stock if v["featured"] and v["status"] != "sold"]
    featured = (featured + [v for v in available if v not in featured])[:6]
    phone = SITE.get("phone", "")
    return {
        **{k: esc(str(v)) for k, v in SITE.items()},
        "base": base,
        "asset_version": ASSET_VERSION,
        "phone_display": esc(phone) if phone else "+94 XX XXX XXXX",
        "call_href": call_link(base),
        "wa_href": wa_link(f"Hello {SITE['name']}, I'm looking for a three wheeler."),
        "wa_sell_href": wa_link(f"Hello {SITE['name']}, I'd like to sell or exchange my three wheeler."),
        "map_src": "https://maps.google.com/maps?q=" + urllib.parse.quote(SITE.get("map_query", "Eravur, Sri Lanka")) + "&z=14&output=embed",
        "map_link": "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(SITE.get("map_query", "Eravur, Sri Lanka")),
        "stock_count": len(available),
        "brand_count": len(brands),
        "lowest_price": rupees(min((v["price"] for v in available), default=0)),
        "brand_options": "".join(f'<option value="{esc(b)}">{esc(b)}</option>' for b in brands),
        "brand_chips": "".join(f'<button class="chip" type="button" data-brand="{esc(b)}" aria-pressed="false">{esc(b)}</button>' for b in brands),
        "featured_cards": cards(featured, base),
        "stock_cards": cards(stock, base),
        "year_min": min((v["year"] for v in stock), default=2000),
        "year_max": max((v["year"] for v in stock), default=2025),
        "price_max": max((v["price"] for v in stock), default=0),
        "og_image": SITE.get("site_url", "") + "assets/img/og.png",
        "budget_options": '<option value="">Any price</option>' + "".join(
            f'<option value="{n * 100000}">Up to {n} lakhs</option>' for n in (10, 12, 14, 16, 18, 20, 25)),
        "year_options": '<option value="">Any year</option>' + "".join(
            f'<option value="{y}">{y} or newer</option>' for y in range(max((v["year"] for v in stock), default=2020), min((v["year"] for v in stock), default=2010) - 1, -1)),
        "vehicle_options": '<option value="Any three wheeler">Any three wheeler</option>' + "".join(
            f'<option value="{esc(v["id"])}: {esc(v["full_title"])}">{esc(v["full_title"])}, {esc(v["colour"])} ({rupees(v["price"])})</option>' for v in available),
        "lease_default": f"{1500000:,}",
    }


def wrap(body, meta, ctx, source):
    ctx = {**ctx, **meta}
    ctx["full_title"] = meta["title"] if meta.get("page") == "index" else f"{meta['title']} | {SITE['name']}, {SITE['town']}"
    layout = render_vars(expand_includes(PARTIALS["layout"]), ctx, "layout")
    content = render_vars(expand_includes(body), ctx, source)
    out = layout.replace("<!-- @content -->", content.strip())
    out = NAV_RE.sub(lambda m: f'data-nav="{m.group(1)}"' + (' aria-current="page"' if m.group(1) == ctx.get("nav") else ""), out)
    banner = f"<!-- Generated by tools/build.py from {source}. Edit that file, then run: python3 tools/build.py -->\n"
    return out.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)


def build_vehicle(v, stock, template):
    base = "../"
    ctx = base_context(stock, base)
    similar = [o for o in stock if o["id"] != v["id"] and o["status"] != "sold"]
    similar.sort(key=lambda o: (o["brand"] != v["brand"], abs(o["price"] - v["price"])))
    photos = v["photos"]
    if photos:
        main = f'<img class="g-main-img" src="../assets/img/stock/{esc(photos[0])}" alt="{esc(v["full_title"])}" loading="eager">'
        thumbs = "".join(
            f'<button class="g-thumb{" is-active" if i == 0 else ""}" type="button" data-src="../assets/img/stock/{esc(p)}" aria-label="Photo {i + 1}"><img src="../assets/img/stock/{esc(p)}" alt="" loading="lazy"></button>'
            for i, p in enumerate(photos)
        ) if len(photos) > 1 else ""
    else:
        main = illustration(v, "tuk tuk--xl")
        thumbs = ""
    specs = [
        ("Year", "ஆண்டு", str(v["year"])),
        ("Registered", "பதிவு", str(v["registered"] or "—")),
        ("Engine", "இயந்திரம்", esc(v["engine"]) or "—"),
        ("Mileage", "ஓடிய தூரம்", f'{v["km"]:,} km' if v["km"] is not None else "—"),
        ("Owners", "உரிமையாளர்கள்", str(v["owners"] or "—")),
        ("Colour", "நிறம்", esc(v["colour"]) or "—"),
        ("Stock ID", "இலக்கம்", esc(v["id"])),
        ("Location", "இடம்", esc(SITE["town"])),
    ]
    status = v["status"]
    ask = (f"Hello {SITE['name']}, is the {v['full_title']} ({v['colour']}, {rupees(v['price'])}, "
           f"stock ID {v['id']}) still available?")
    ctx.update({
        "v_id": esc(v["id"]),
        "v_title": esc(v["title"]),
        "v_full_title": esc(v["full_title"]),
        "v_colour": esc(v["colour"]),
        "v_year": v["year"],
        "v_price": rupees(v["price"]),
        "v_price_raw": v["price"],
        "v_lakhs": lakhs(v["price"]),
        "v_badge": badge(v),
        "v_status": status,
        "v_main": main,
        "v_thumbs": thumbs,
        "v_specs": "".join(f'<div><dt>{en}<small lang="ta">{ta}</small></dt><dd>{val}</dd></div>' for en, ta, val in specs),
        "v_highlights": "".join(f"<li>{esc(h)}</li>" for h in v["highlights"]) or "<li>Ask us for the full history of this vehicle</li>",
        "v_notes": f'<p class="vd-notes">{esc(v["notes"])}</p>' if v["notes"] else "",
        "v_wa_href": wa_link(ask),
        "v_similar": cards(similar[:3], base),
        "v_og_image": (SITE.get("site_url", "") + "assets/img/stock/" + photos[0]) if photos else ctx["og_image"],
        "v_monthly_hint": f"{rupees(monthly(v['price']))} a month",
        "v_sold_note": {
            "sold": '<p class="vd-flag vd-flag--sold">This three wheeler has been sold. See similar ones below.</p>',
            "reserved": '<p class="vd-flag">Reserved for a customer. Ask us to put you on the waiting list.</p>',
        }.get(status, ""),
        "lease_default": f"{v['price']:,}",
    })
    meta = {
        "page": "vehicle",
        "nav": "stock",
        "title": f"{v['full_title']} for sale, {rupees(v['price'])}",
        "description": f"{v['full_title']}, {v['colour']}, {v['km'] or 0:,} km, {v['engine']}. {rupees(v['price'])} at {SITE['name']}, {SITE['town']}.",
        "og_image": ctx["v_og_image"],
    }
    return wrap(template, meta, ctx, "src/vehicle.html")


def check_links(outputs):
    problems = []
    for name, out in outputs.items():
        folder = (ROOT / name).parent
        for href in re.findall(r'(?:href|src)="([^"#?:]+\.(?:html|css|js|png|jpg|jpeg|webp|svg|woff2))(?:[?#][^"]*)?"', out):
            if href.startswith(("http", "//")):
                continue
            if not (folder / href).resolve().exists() and (folder / href).resolve().name not in {pathlib.Path(n).name for n in outputs}:
                problems.append(f"{name}: missing {href}")
    return problems


def main():
    check = "--check" in sys.argv
    stock = load_stock()
    outputs = {}
    for path in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_meta(path.read_text(encoding="utf-8"), path.name)
        meta.setdefault("page", path.stem)
        meta.setdefault("nav", path.stem)
        meta.setdefault("og_image", "")
        ctx = base_context(stock, "")
        if not meta["og_image"]:
            meta["og_image"] = ctx["og_image"]
        outputs[path.name] = wrap(body, meta, ctx, f"src/pages/{path.name}")
    template = (SRC / "vehicle.html").read_text(encoding="utf-8")
    for v in stock:
        outputs[f"vehicles/{v['slug']}.html"] = build_vehicle(v, stock, template)

    problems = check_links(outputs)
    for p in problems:
        print("warning:", p)

    stale = []
    if not check:
        (ROOT / "vehicles").mkdir(exist_ok=True)
        keep = {f"vehicles/{v['slug']}.html" for v in stock}
        for old in (ROOT / "vehicles").glob("*.html"):
            if f"vehicles/{old.name}" not in keep:
                old.unlink()  # a vehicle removed from stock.csv
    for name, out in outputs.items():
        target = ROOT / name
        if check:
            if not target.exists() or target.read_text(encoding="utf-8") != out:
                stale.append(name)
        else:
            target.write_text(out, encoding="utf-8")
    if check and stale:
        print("Out of date (run python3 tools/build.py):", ", ".join(stale))
        return 1
    print(("Checked " if check else "Built ") + f"{len(outputs)} pages ({len(stock)} vehicles)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
