#!/usr/bin/env python3
"""Anteprime social (og:image) 1200x630, una per lingua del sito (issue #2).

Legge il payoff da i18n/<lang>.toml (footer_tagline), compone una card HTML sulla foto
reale del capannone (static/img/sede/magazzino-1.webp) e la fotografa con Chrome headless.
Uscita: static/img/og/<lang>.jpg  (il template baseof.html le usa come og:image di default).

Uso:  python3 tools/og_langs.py            # tutte le lingue
      python3 tools/og_langs.py it de zh   # solo alcune
Richiede google-chrome e la rete (font Inter / Noto Sans SC da Google Fonts).
"""
import base64, html, subprocess, sys, tempfile, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static/img/og"
PHOTO = ROOT / "static/img/sede/magazzino-1.webp"

# Formato numerico e didascalie dei due dati chiave, coerenti con home_description di ogni lingua.
NBSP = " "
DOT, SP, COMMA = ("19.000", "25.000"), ("19" + NBSP + "000", "25" + NBSP + "000"), ("19,000", "25,000")
LANGS = {
    "it": (DOT, "coperti", "scoperti"),
    "en": (COMMA, "covered", "open-air"),
    "de": (DOT, "überdacht", "Freifläche"),
    "fr": (SP, "couverts", "découverts"),
    "es": (DOT, "cubiertos", "descubiertos"),
    "pt": (SP, "cobertos", "descobertos"),
    "nl": (DOT, "overdekt", "buitenterrein"),
    "pl": (SP, "powierzchni krytej", "powierzchni otwartej"),
    "ro": (DOT, "acoperiți", "descoperiți"),
    "el": (DOT, "στεγασμένοι χώροι", "υπαίθριοι χώροι"),
    "cs": (SP, "krytých ploch", "venkovních ploch"),
    "hu": (SP, "fedett terület", "nyitott terület"),
    "sv": (SP, "under tak", "utomhus"),
    "bg": (SP, "закрити площи", "открити площи"),
    "hr": (DOT, "natkrivenog prostora", "otvorenog prostora"),
    "da": (DOT, "overdækket", "udendørs"),
    "sk": (SP, "krytých plôch", "vonkajších plôch"),
    "fi": (SP, "katettua", "ulkoaluetta"),
    "lt": (SP, "dengtų plotų", "atvirų plotų"),
    "lv": (SP, "slēgtu platību", "atklātu platību"),
    "sl": (DOT, "pokritih površin", "odprtih površin"),
    "et": (SP, "katusealust pinda", "välipinda"),
    "ga": (COMMA, "faoi dhíon", "amuigh"),
    "mt": (COMMA, "koperti", "miftuħa"),
    "zh": (COMMA, "室内面积", "露天场地"),
}

MARK = """<svg class="mark" viewBox="4 0 72 80"><defs><linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
<stop offset="0%" stop-color="#0f2b4a"/><stop offset="100%" stop-color="#1a4a7a"/></linearGradient></defs>
<polygon points="40,4 72,22 72,58 40,76 8,58 8,22" fill="url(#g)" stroke="rgba(255,255,255,.35)" stroke-width="1.2"/>
<polygon points="40,12 64,26 64,54 40,68 16,54 16,26" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="1"/>
<path d="M20,46 L40,36 M60,46 L40,36 M40,64 L40,36" stroke="#e67e22" stroke-width="3" stroke-linecap="round"/>
<circle cx="40" cy="36" r="6" fill="#e67e22"/><circle cx="40" cy="36" r="3" fill="#fff"/>
<circle cx="20" cy="46" r="3.5" fill="rgba(255,255,255,0.7)"/><circle cx="60" cy="46" r="3.5" fill="rgba(255,255,255,0.7)"/>
<circle cx="40" cy="64" r="3.5" fill="rgba(255,255,255,0.7)"/>
<path d="M40,28 L40,16 M36,20 L40,16 L44,20" stroke="#fff" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>"""

TPL = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;500;700;800&family=Noto+Sans+SC:wght@400;700&display=block" rel="stylesheet">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{position:relative;font-family:Inter,"Noto Sans SC",sans-serif;color:#fff;
 background:#0f2b4a url(data:image/webp;base64,{photo}) center 55%/cover no-repeat}}
.shade{{position:absolute;inset:0;background:
 linear-gradient(90deg,rgba(10,30,54,.94) 0%,rgba(12,36,64,.80) 40%,rgba(15,43,74,.30) 66%,rgba(15,43,74,.05) 100%),
 linear-gradient(0deg,rgba(10,30,54,.55) 0%,rgba(10,30,54,0) 35%)}}
.wrap{{position:absolute;left:72px;top:64px;right:330px;bottom:60px;display:flex;flex-direction:column}}
.brand{{display:flex;align-items:center;gap:22px}}
.mark{{width:92px;height:102px;filter:drop-shadow(0 6px 18px rgba(0,0,0,.45))}}
.n1{{font-size:27px;font-weight:300;letter-spacing:3px;opacity:.92}}
.n2{{font-size:52px;font-weight:800;letter-spacing:1.5px;line-height:1}}
.tag{{margin-top:40px;font-size:{tagsize}px;line-height:1.3;font-weight:500;max-width:760px;text-shadow:0 2px 12px rgba(0,0,0,.4)}}
.stats{{margin-top:auto;display:flex;gap:44px}}
.s b{{display:block;font-size:46px;font-weight:800;color:#f39c4a;letter-spacing:.5px;line-height:1.05}}
.s span{{font-size:21px;opacity:.9}}
.url{{position:absolute;right:56px;bottom:40px;font-size:22px;font-weight:700;letter-spacing:.5px;
 background:rgba(10,30,54,.78);padding:10px 18px;border-radius:8px;border-left:4px solid #e67e22}}
.bar{{position:absolute;left:0;right:0;bottom:0;height:10px;background:#e67e22}}
</style></head><body><div class="shade"></div>
<div class="wrap">
 <div class="brand">{mark}<div><div class="n1">CONSORZIO LOGISTICO</div><div class="n2">LATINA SCALO</div></div></div>
 <div class="tag">{tag}</div>
 <div class="stats"><div class="s"><b>{n1} m²</b><span>{l1}</span></div><div class="s"><b>{n2} m²</b><span>{l2}</span></div></div>
</div>
<div class="url">consorziologistico.it</div><div class="bar"></div></body></html>"""


def render(lang: str, photo_b64: str, tmp: Path) -> Path:
    (n1, n2), l1, l2 = LANGS[lang]
    tag = tomllib.loads((ROOT / f"i18n/{lang}.toml").read_text())["footer_tagline"]
    size = 38 if len(tag) <= 70 else 34 if len(tag) <= 85 else 31
    page = tmp / f"{lang}.html"
    page.write_text(TPL.format(lang=lang, photo=photo_b64, mark=MARK, tag=html.escape(tag), tagsize=size,
                               n1=n1, n2=n2, l1=html.escape(l1), l2=html.escape(l2)))
    png = tmp / f"{lang}.png"
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", "--window-size=1200,630", "--virtual-time-budget=8000",
                    f"--screenshot={png}", page.as_uri()], check=True, capture_output=True)
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{lang}.png"
    # JPEG ~170 KB: leggero per i crawler dei social, che comunque ricomprimono
    subprocess.run(["convert", str(png), "-strip", "-quality", "92", str(dst.with_suffix(".jpg"))], check=True)
    return dst.with_suffix(".jpg")


def main():
    langs = sys.argv[1:] or list(LANGS)
    photo_b64 = base64.b64encode(PHOTO.read_bytes()).decode()
    with tempfile.TemporaryDirectory() as t:
        for lang in langs:
            print(render(lang, photo_b64, Path(t)).relative_to(ROOT))


if __name__ == "__main__":
    main()
