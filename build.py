#!/usr/bin/env python3
"""Builds the site: wraps each src/*.html fragment in the shared header and footer.
Run `python3 build.py` after editing src/ or the details below."""
import json
import os
import re
import shutil
from html import escape
from pathlib import Path
from urllib.parse import quote

from motifs import ART, patch, portrait

NAME = "Naulo Labs"
PADHAIHUB = "https://demo.lineacademy.edu.np/"
AXIS = "https://axiswork.vercel.app/"
# Fill these in before publishing. Blank ones show as dashed placeholders locally and are left out of dist/
CONTACT = {"Email": "", "Phone": "", "Office": ""}
WHATSAPP = ""  # with country code, e.g. +977 followed by the number
SITE_URL = ""  # e.g. https://naulolabs.com.np (no trailing slash), once the domain is live
if not SITE_URL and os.environ.get("VERCEL_PROJECT_PRODUCTION_URL"):
    SITE_URL = "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"]  # Vercel fills in the live domain
PERSON = {"Name": "", "Title": ""}  # used on the business card and email signature, and signs the note below
NOTE = ""  # the note on the About page. Leave an empty line between paragraphs
# People on the About page. Photo is a file in assets/, e.g. "assets/name.jpg" (portrait shape works best)
TEAM = [
    {"name": "", "role": "", "photo": ""},
    {"name": "", "role": "", "photo": ""},
    {"name": "", "role": "", "photo": ""},
]

NAV = [("services", "Services"), ("apps", "Our apps"), ("about", "About"), ("faq", "FAQ")]
ROOT = Path(__file__).parent

# Logo mark on a 12x12 grid: an N whose two gaps are the stepped triangles of the woven cloth.
UPPER = "M5 0H9V8H8V6H7V4H6V2H5Z"
LOWER = "M7 12H3V4H4V6H5V8H6V10H7Z"
MARK = f'<symbol id="mark" viewBox="0 0 12 12"><rect width="12" height="12" fill="var(--mark,#232c52)"/><path fill="#a9c3de" d="{UPPER}"/><path fill="#ecd6a4" d="{LOWER}"/></symbol>'


FONT = "https://fonts.googleapis.com/css2?family=Anek+Devanagari:wdth,wght@75..125,100..800&amp;display=swap"


def nepali_font(body):
    """The full Nepali font file is 700 KB, so ask for only the characters a page uses (plus calendar digits)."""
    chars = set(re.findall("[\u0900-\u097f]", body))
    if not chars:
        return ""
    text = quote("".join(sorted(chars | set("०१२३४५६७८९"))))
    return f'\n<link rel="stylesheet" href="{FONT}&amp;text={text}">'


def icon(name):
    return f'<svg class="ic" aria-hidden="true"><use href="#{name}"/></svg>'


def todo(text):
    return f'<span class="todo">{text}</span>'


def contact_rows(draft):
    rows = []
    sample = {"Email": "you@example.com", "Phone": "Your phone number", "WhatsApp": "Your WhatsApp number", "Office": "Your street and city"}
    details = {"Email": CONTACT["Email"], "Phone": CONTACT["Phone"], "WhatsApp": WHATSAPP, "Office": CONTACT["Office"]}
    for label, value in details.items():
        v = escape(value)
        if not value:
            if not draft:
                continue
            v = todo(sample[label])
        elif label == "WhatsApp":
            v = f'<a href="https://wa.me/{re.sub(r"[^0-9]", "", value)}">{v}</a>'
        elif label == "Email":
            v = f'<a href="mailto:{v}">{v}</a>'
        elif label == "Phone":
            v = f'<a href="tel:{re.sub(r"[^+0-9]", "", value)}">{v}</a>'
        rows.append(f"<div><dt>{label}</dt><dd>{v}</dd></div>")
    return "\n".join(rows) or "<div><dt>Contact details</dt><dd>Coming soon</dd></div>"


def note(draft):
    """The signed note on the About page. Left out of dist/ until it is written."""
    if not NOTE and not draft:
        return ""
    if NOTE:
        text = "".join(f'<p class="big">{escape(p)}</p>' for p in NOTE.strip().split("\n\n"))
    else:
        text = (f'<p class="big">{todo("Your note goes here. Write three or four lines the way you would say them out loud.")}</p>'
                f'<p class="big">{todo("You could cover why you started, what you enjoy building, and what people can expect from you.")}</p>')
    name = escape(PERSON["Name"]) or (todo("Your name") if draft else "")
    title = escape(PERSON["Title"]) or (todo("Your title") if draft else "")
    sign = f'<p class="sign"><b>{name}</b>{title}</p>' if name else ""
    return f'''<section class="mist">
  <div class="wrap split">
    <h2>Why we started</h2>
    <div class="letter">{text}{sign}</div>
  </div>
</section>'''


def team(draft):
    """People on the About page, each in a woven frame. Anyone without a name is left out of dist/."""
    people = []
    for i, p in enumerate(TEAM):
        if not p["name"] and not draft:
            continue
        photo = f'<img src="{escape(p["photo"])}" alt="{escape(p["name"])}" loading="lazy">' if p["photo"] else ""
        name = escape(p["name"]) or todo("Full name")
        role = escape(p["role"]) or (todo("What they do") if draft else "")
        people.append(f'<li><div class="frame">{portrait(i)}{photo}</div><h3>{name}</h3><p>{role}</p></li>')
    if not people:
        return ""
    return f'''<section>
  <div class="wrap">
    <h2>Meet the team</h2>
    <ul class="team">{"".join(people)}</ul>
  </div>
</section>'''


def url(slug):
    return f"{SITE_URL}/" if slug == "index" else f"{SITE_URL}/{slug}"


def public(page):
    """The version visitors get: links work from any address (/about, not about.html)."""
    def link(m):
        path = re.sub(r"\.html(?=#|$)", "", m[2])
        return f'{m[1]}="/{re.sub(r"^index(?=#|$)", "", path)}"'
    return re.sub(r'(href|src)="(?!https?:|mailto:|tel:|data:|#|/)([^"]+)"', link, page)


def schema():
    """Tells search engines the company's name, logo and contact details (home page only)."""
    org = {"@type": "Organization", "@id": f"{SITE_URL}/#org", "name": NAME, "alternateName": "नौलो ल्याब्स",
           "url": f"{SITE_URL}/", "logo": f"{SITE_URL}/assets/logo.png",
           "description": "Software company in Nepal that builds websites, mobile apps and business systems."}
    if CONTACT["Email"]:
        org["email"] = CONTACT["Email"]
    if CONTACT["Phone"]:
        org["telephone"] = CONTACT["Phone"]
    if CONTACT["Office"]:
        org["address"] = {"@type": "PostalAddress", "streetAddress": CONTACT["Office"], "addressCountry": "NP"}
    site = {"@type": "WebSite", "name": NAME, "alternateName": "नौलो ल्याब्स", "url": f"{SITE_URL}/",
            "publisher": {"@id": org["@id"]}}
    data = {"@context": "https://schema.org", "@graph": [org, site]}
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def page(slug, title, desc, body):
    links = "".join(
        f'<a href="{s}.html"{" aria-current=page" if s == slug else ""}>{t}</a>' for s, t in NAV
    )
    here = " aria-current=page" if slug == "contact" else ""
    seo = ""
    if slug == "404":
        seo = '\n<meta name="robots" content="noindex">'
    elif SITE_URL:
        seo = f'''
<link rel="canonical" href="{url(slug)}">
<meta property="og:url" content="{url(slug)}">
<meta property="og:image" content="{SITE_URL}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{NAME}: You name it, we build it.">
<meta name="twitter:card" content="summary_large_image">'''
        if slug == "index":
            seo += f'\n<script type="application/ld+json">{schema()}</script>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="theme-color" content="#dbe6f2">
<link rel="icon" href="assets/favicon.png" type="image/png">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">{seo}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONT}">{nepali_font(body)}
<link rel="stylesheet" href="style.css">
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  {MARK}
  <symbol id="go" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
  <pattern id="weft" width="2" height="2" patternUnits="userSpaceOnUse"><path fill="#232c52" fill-opacity=".16" d="M0 .87H2V1H0ZM0 1.87H2V2H0Z"/><path fill="#fff" fill-opacity=".22" d="M0 .12H1V.3H0ZM1 1.12H2V1.3H1Z"/></pattern>
</svg>
<a class="hide" href="#main">Skip to content</a>
<header>
  <div class="wrap">
    <a class="brand" href="index.html"><svg aria-hidden="true"><use href="#mark"/></svg>{NAME}</a>
    <nav class="nav" aria-label="Main">{links}<a class="btn solid" href="contact.html"{here}>Contact us</a></nav>
    <details class="menu"><summary>Menu</summary><nav aria-label="Mobile">{links}<a href="contact.html"{here}>Contact us</a></nav></details>
  </div>
</header>
<main id="main">
{body}
</main>
<footer>
  <canvas data-cloth="strip" aria-hidden="true"></canvas>
  <div class="wrap">
    <div class="cols">
      <div class="about"><a class="brand" href="index.html"><svg aria-hidden="true"><use href="#mark"/></svg>{NAME}</a><p>You name it, we build it.</p></div>
      <div><h2>Our apps</h2><ul><li><a href="{PADHAIHUB}">PadhaiHub</a></li><li><a href="{AXIS}">Axis Work</a></li></ul></div>
      <div><h2>Company</h2><ul><li><a href="services.html">Services</a></li><li><a href="apps.html">Our apps</a></li><li><a href="about.html">About</a></li><li><a href="faq.html">FAQ</a></li><li><a href="contact.html">Contact</a></li></ul></div>
      <div><h2>Legal</h2><ul><li><a href="privacy.html">Privacy</a></li><li><a href="terms.html">Terms</a></li></ul></div>
    </div>
    <p class="base" style="margin:0;max-width:none">© 2026 {NAME}</p>
  </div>
</footer>
<script src="site.js"></script>
</body>
</html>
"""


def build():
    # dist/ holds only what visitors should get. Never upload the whole project: it has private notes.
    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    dist.mkdir()
    for draft in (True, False):  # the draft goes in the project folder with placeholders showing, the real one in dist/
        values = {"PADHAIHUB": PADHAIHUB, "AXIS": AXIS, "EMAIL": escape(CONTACT["Email"]), "GO": icon("go"),
                  "CONTACT_ROWS": contact_rows(draft), "NOTE": note(draft), "TEAM": team(draft),
                  **{f"PATCH_{k}": patch(k) for k in ART}}
        for src in sorted((ROOT / "src").glob("*.html")):
            title, desc, body = src.read_text().split("\n", 2)
            html = page(src.stem, title, desc, re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], body))
            if draft:
                (ROOT / src.name).write_text(html)
            else:
                (dist / src.name).write_text(public(html))
                print("built", src.name)
    slugs = [f.stem for f in sorted((ROOT / "src").glob("*.html")) if f.stem != "404"]
    robots = "User-agent: *\nAllow: /\n"
    if SITE_URL:
        robots += f"\nSitemap: {SITE_URL}/sitemap.xml\n"
        urls = "".join(f"  <url><loc>{url(s)}</loc></url>\n" for s in slugs)
        (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
    (ROOT / "robots.txt").write_text(robots)
    for f in [ROOT / "style.css", ROOT / "site.js", ROOT / "robots.txt", ROOT / "sitemap.xml"]:
        if f.exists():
            shutil.copy(f, dist)
    shutil.copytree(ROOT / "assets", dist / "assets")
    print("dist/ is ready to publish")
    missing = [k for k, v in CONTACT.items() if not v]
    if not SITE_URL:
        print("SITE_URL is blank: no sitemap, canonical links, company data or link previews yet")
    if missing:
        print("NOT READY TO PUBLISH, missing contact details:", ", ".join(missing))


if __name__ == "__main__":
    build()
