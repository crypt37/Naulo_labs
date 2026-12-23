#!/usr/bin/env python3
"""Rebuilds the brand kit from the details at the top of ../build.py.
Needs macOS and Google Chrome. Run: python3 brand/build_brand.py
Only some files: python3 brand/build_brand.py flyer card"""
import json, re, shutil, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from build import AXIS, CONTACT, LOWER, NAME, PADHAIHUB, PERSON, SITE_URL, UPPER

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WORDS = json.loads((HERE / "src/wordmark.json").read_text())
INK, SKY, SAND, CREAM = "#232c52", "#a9c3de", "#ecd6a4", "#fbf8f1"
for d in ("logo", "social", "print"):
    (HERE / d).mkdir(exist_ok=True)

# ---------- logo ----------
def mark(n, up, lo):
    if up is None:  # one colour: the gaps are real holes
        return f'<path fill="{n}" fill-rule="evenodd" d="M0 0H12V12H0Z{UPPER}{LOWER}"/>'
    return f'<path fill="{n}" d="M0 0H12V12H0Z"/><path fill="{up}" d="{UPPER}"/><path fill="{lo}" d="{LOWER}"/>'

def word(key, x, y, h, color):
    x0, y0, x1, y1 = WORDS[key]["box"]
    k = h / (y1 - y0)
    return f'<path fill="{color}" transform="translate({x - x0 * k:.4f} {y - y0 * k:.4f}) scale({k:.5f})" d="{WORDS[key]["d"]}"/>', (x1 - x0) * k

def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.3f} {h:.3f}" width="{w*20:.0f}" height="{h*20:.0f}" role="img" aria-label="{NAME}">{body}</svg>'

SCHEMES = {"color": (INK, SKY, SAND, INK), "reversed": (CREAM, "#7f9fce", "#dba99b", "#ffffff"),
           "navy": (INK, None, None, INK), "white": ("#ffffff", None, None, "#ffffff")}
LOGOS = {}
for name, (n, up, lo, text) in SCHEMES.items():
    LOGOS[f"mark-{name}"] = svg(12, 12, mark(n, up, lo))
    for key, label, h in (("en", "horizontal", 6.4), ("ne", "horizontal-nepali", 8.4)):
        t, tw = word(key, 15.2, (12 - h) / 2, h, text)
        LOGOS[f"{label}-{name}"] = svg(15.2 + tw, 12, mark(n, up, lo) + t)
    t, tw = word("en", 0, 14.6, 3.9, text)
    LOGOS[f"stacked-{name}"] = svg(tw, 18.5, f'<g transform="translate({(tw - 12) / 2:.3f} 0)">{mark(n, up, lo)}</g>{t}')
for name, s in LOGOS.items():
    (HERE / "logo" / f"{name}.svg").write_text(s)
(ROOT / "assets/favicon.svg").write_text(LOGOS["mark-color"])

# ---------- rendering ----------
tmp = Path(tempfile.mkdtemp())
jobs = []

def chrome(i, html, args):
    f, out = tmp / f"{i}.html", Path(next(a for a in args if a.startswith(("--screenshot", "--print-to-pdf"))).split("=", 1)[1])
    f.write_text(html)
    out.unlink(missing_ok=True)
    wait = ["--virtual-time-budget=6000"] if "site.js" in html else []
    for attempt in range(3):  # headless Chrome sometimes exits early or hangs, so judge it by the file it leaves
        try:
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", "--allow-file-access-from-files",
                f"--user-data-dir={tmp}/p{i}-{attempt}", *wait, *args, f.as_uri()], capture_output=True, timeout=25)
        except subprocess.TimeoutExpired:
            pass
        if out.exists() and out.stat().st_size:
            return
    raise RuntimeError(f"Chrome could not render {out.name}. Run this again.")

def doc(body, css=""):
    return f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><base href="{ROOT.as_uri()}/">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anek+Devanagari:wdth,wght@75..125,100..800&display=swap">
<link rel="stylesheet" href="style.css"><style>{(HERE / 'src/kit.css').read_text()}{css}</style><body>{body}<script src="site.js"></script></body></html>"""

def png(path, w, h, html, scale=1, transparent=False):
    args = [f"--window-size={w},{h}", f"--force-device-scale-factor={scale}", f"--screenshot={path}"]
    jobs.append((html, args + (["--default-background-color=00000000"] if transparent else [])))

def pdf(path, html):
    jobs.append((html, ["--no-pdf-header-footer", f"--print-to-pdf={path}"]))

def logo(name, h):
    w, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', LOGOS[name]).groups())
    return re.sub(r'width="\d+" height="\d+"', f'width="{h * w / vh:.2f}" height="{h}" style="display:block"', LOGOS[name], count=1)

def cloth(seed, cell, style, kind="full"):
    return f'<canvas data-cloth="{kind}" data-seed="{seed}" data-cell="{cell}" data-scale="3" style="{style}"></canvas>'

def qr(url):
    code = f'''import CoreImage
let f=CIFilter(name:"CIQRCodeGenerator")!;f.setValue("{url}".data(using:.utf8),forKey:"inputMessage");f.setValue("M",forKey:"inputCorrectionLevel")
let i=f.outputImage!,n=Int(i.extent.width);var b=[UInt8](repeating:0,count:n*n*4)
CIContext().render(i,toBitmap:&b,rowBytes:n*4,bounds:i.extent,format:.RGBA8,colorSpace:nil)
for y in 0..<n{{print((0..<n).map{{b[(y*n+$0)*4]<128 ?"1":"0"}}.joined())}}'''
    rows = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True, check=True).stdout.split()
    n = len(rows)
    d = "".join(f"M{x} {y}h1v1h-1z" for y, r in enumerate(rows) for x, c in enumerate(r) if c == "1")
    return f'<svg class="qr" viewBox="-3 -3 {n+6} {n+6}" shape-rendering="crispEdges"><rect x="-3" y="-3" width="{n+6}" height="{n+6}" fill="#fff"/><path fill="{INK}" d="{d}"/></svg>'

def host(url):
    return re.sub(r"^https?://|/$", "", url)

def slot(value, label):
    return escape(value) if value else f'<span class="todo">{label}</span>'

contact_lines = "".join(f"<li>{slot(v, k)}</li>" for k, v in CONTACT.items()) + f"<li>{slot(host(SITE_URL), 'Website')}</li>"

PHONES = '<div class="phones"><div class="phone"><img src="assets/discover.png"></div><div class="phone"><img src="assets/home.png"></div></div>'
home = (ROOT / "src/index.html").read_text()
MONTH = re.search(r'<div class="month">.*?<p class="note">', home, re.S)[0]
MONTH = re.sub(r'<div class="rate">.*?</div>', "", MONTH, flags=re.S) + "Sample figures with a flat 5% deduction.</p></div>"
PADHAI = '<p class="name"><img src="assets/padhaihub.png">PadhaiHub</p>'
AXISN = '<p class="name"><img src="assets/axis-work.svg">Axis Work</p>'
def by(scheme): return f'<div class="by">{logo("horizontal-" + scheme, 54)}</div>'

# ---------- icons and logo PNGs ----------
def bare(name, w, h, bg="transparent", pad=0.0):
    return f'<!DOCTYPE html><style>body{{margin:0;width:{w}px;height:{h}px;display:grid;place-items:center;background:{bg}}}</style>' + logo(name, h * (1 - 2 * pad))

for name in LOGOS:
    vw, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', LOGOS[name]).groups())
    png(HERE / f"logo/{name}.png", round(500 * vw / vh) + 1, 500, bare(name, round(500 * vw / vh) + 1, 500), 2, True)
png(ROOT / "assets/apple-touch-icon.png", 540, 540, bare("mark-color", 540, 540, "#dbe6f2", .16))
png(ROOT / "assets/logo.png", 600, 600, bare("mark-color", 600, 600, "#ffffff", .1))
png(ROOT / "assets/favicon.png", 576, 576, bare("mark-color", 576, 576))
png(HERE / "social/profile-picture.png", 1080, 1080, bare("mark-color", 1080, 1080, "#dbe6f2", .24))

# ---------- social ----------
S = HERE / "social"
POST = (1080, 1350)
def post(cls, body): return doc(f'<div class="post {cls}">{body}</div>')

png(S / "post-1-launch.png", *POST, post("mist launch", f'{logo("horizontal-color", 84)}<h1>You name it,<br>we build it.</h1>{cloth(4021, 18, "left:0;bottom:0;width:100%;height:560px")}'))
png(S / "post-2-padhaihub.png", *POST, post("bluep", f'{PADHAI}<h1>Run your batches and exams from one place.</h1>{PHONES}<div class="bar"><b>{host(PADHAIHUB)}</b>{by("color")}</div>'))
png(S / "post-3-axis-work.png", *POST, post("sand", f'{AXISN}<h1>From <span style="white-space:nowrap">clock-in</span> to payslip.</h1><div class="zoom">{MONTH}</div><div class="bar"><b>{host(AXIS)}</b>{by("color")}</div>'))
png(S / "post-4-services.png", *POST, post("navy", f'{logo("horizontal-reversed", 84)}<h1>What do you want built?</h1><ul><li>Websites and online stores</li><li>Mobile apps</li><li>Business systems</li></ul>{cloth(77, 18, "left:0;bottom:0;width:100%;height:270px")}'))
png(S / "post-5-the-name.png", *POST, post("name5", f'{cloth(905, 18, "inset:0;width:100%;height:100%")}<div class="panel"><b lang="ne">नौलो</b><p>Naulo means “new”.</p>{logo("horizontal-color", 74)}</div>'))
png(S / "story-launch.png", 1080, 1920, post("mist story", f'{logo("horizontal-color", 92)}<h1>You name it,<br>we build it.</h1><div class="two">{PADHAI}{AXISN}</div>{cloth(4021, 18, "left:0;bottom:0;width:100%;height:790px")}'))
png(ROOT / "assets/og.png", 1200, 630, post("mist wide og", f'<div>{logo("horizontal-color", 64)}<h1>You name it,<br>we build it.</h1></div>{cloth(4021, 12, "right:0;top:0;width:440px;height:100%")}'))
png(S / "facebook-cover.png", 1640, 624, post("mist wide fb", f'{cloth(77, 13, "inset:0;width:100%;height:100%")}<div class="plate">{logo("horizontal-color", 110)}<p>You name it, we build it.</p></div>'))
png(S / "linkedin-cover.png", 1128, 191, post("mist wide li", f'{cloth(77, 8, "right:0;top:0;width:430px;height:100%")}<h1>You name it,<br>we build it.</h1>'), 2)

# ---------- print ----------
P = HERE / "print"
pdf(P / "business-card.pdf", doc(f'''<div class="card front">{cloth(77, 5.4, "left:0;bottom:0;width:100%;height:19mm")}<div class="in">{logo("horizontal-color", 44)}</div></div>
<div class="card back"><div class="in"><p class="who">{slot(PERSON["Name"], "Your name")}</p><p class="ttl">{slot(PERSON["Title"], "Your title")}</p><ul>{contact_lines}</ul></div>{cloth(77, 5.4, "right:0;top:0;width:17mm;height:100%")}</div>''',
    "@page{size:96mm 60mm;margin:0}"))

def flyer(path, cls, head, h1, lede, visual, points, url):
    lis = "".join(f"<li><b>{a}</b>{b}</li>" for a, b in points)
    pdf(path, doc(f'''<div class="fly {cls}"><div class="hd"><div>{head}<h1>{h1}</h1><p>{lede}</p></div><div class="vis">{visual}</div></div>
<ul class="pts">{lis}</ul><div class="foot">{qr(url) if url else ""}<div class="go">{f"<p>Scan or visit</p><b>{host(url)}</b>" if url else "<b>Send us your idea, even if it’s only one line long.</b>"}</div><div class="us">{logo("horizontal-color", 34)}<ul>{contact_lines}</ul></div></div>{cloth(77, 6, "left:0;bottom:0;width:100%;height:48px")}</div>''',
        "@page{size:A4;margin:0}"))

flyer(P / "flyer-padhaihub.pdf", "bluep", PADHAI, "Run your batches and exams from one place.", "Learning management for institutes and coaching centers.", PHONES, [
    ("Courses and batches", "Create a course once and run it for as many batches as you need."),
    ("Enrollment", "Students join free courses instantly. Paid courses wait for your approval."),
    ("Exams and results", "Timed exams with automatic grading, scores and ranks."),
    ("Student app", "Lessons, exams, points and progress on the phone."),
    ("A view for each role", "Students, teachers and admins sign in to their own tools."),
    ("Protected records", "Each institute’s data is kept separate, and admin actions are logged.")], PADHAIHUB)
flyer(P / "flyer-axis-work.pdf", "sand", AXISN, "From <span style='white-space:nowrap'>clock-in</span> to payslip.", "Payroll, attendance and leave for teams in Nepal.", MONTH, [
    ("Attendance", "Staff clock in by app, QR code or fingerprint kiosk."),
    ("Nepali calendar", "Bikram Sambat dates with Nepal’s public holidays."),
    ("Leave and corrections", "Employees send requests, and managers review them in one queue."),
    ("Payroll", "Pay, overtime and deductions calculated from the month’s attendance."),
    ("Payslips", "Employees open their own payslips to see earnings, deductions and net pay."),
    ("Protected records", "Each company’s data is kept separate, and payroll actions are logged.")], AXIS)
flyer(P / "flyer-services.pdf", "mist", logo("horizontal-color", 46), "You name it, we build it.", "Any kind of software, for any kind of business.", cloth(4021, 9, "inset:0;width:100%;height:100%"), [
    ("Websites", "Company sites, landing pages and customer portals."),
    ("Mobile apps", "Android and iPhone apps for your customers, staff or members."),
    ("Online stores and booking", "Take orders and appointments online, and manage them in one place."),
    ("Business systems", "Sales, stock, billing, customer records and reports."),
    ("HR, payroll and learning", "See what we can do in Axis Work and PadhaiHub, our own apps."),
    ("Your own idea", "Something nobody sells yet? Bring it to us.")], SITE_URL)
png(tmp / "head.png", 1000, 120, bare("horizontal-color", 1000, 120).replace("place-items:center", "place-items:center start"), 2)
# Chrome hangs on a 60px-tall window, so render 400 and crop to the top 15% in the letterhead
png(tmp / "strip.png", 1588, 400, doc(cloth(77, 8, "left:0;top:0;width:100%;height:60px")))

only = sys.argv[1:] and [*sys.argv[1:], "head.png", "strip.png"]
jobs = [j for j in jobs if not only or any(o in " ".join(j[1]) for o in only)]
with ThreadPoolExecutor(6) as pool:
    list(pool.map(lambda j: chrome(j[0], *j[1]), enumerate(jobs)))

# ---------- letterhead (Word) ----------
def picture(rid, cx, cy, crop=0):
    return f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{rid}" name="Picture {rid}" descr="{NAME}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{rid}" name="p{rid}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId1"/><a:srcRect b="{crop}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PK = "http://schemas.openxmlformats.org/package/2006"
CT = "application/vnd.openxmlformats-officedocument.wordprocessingml"
def rels(*items): return f'{X}<Relationships xmlns="{PK}/relationships">' + "".join(f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{g}"/>' for i, t, g in items) + "</Relationships>"
def para(t, extra=""): return f'<w:p><w:pPr>{extra}</w:pPr><w:r><w:t>{escape(t)}</w:t></w:r></w:p>'
line = "   |   ".join([v or f"[{k}]" for k, v in CONTACT.items()] + [host(SITE_URL) or "[Website]"])
with zipfile.ZipFile(P / "letterhead.docx", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", f'{X}<Types xmlns="{PK}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="{CT}.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{CT}.styles+xml"/><Override PartName="/word/header1.xml" ContentType="{CT}.header+xml"/><Override PartName="/word/footer1.xml" ContentType="{CT}.footer+xml"/></Types>')
    z.writestr("_rels/.rels", rels(("rId1", "officeDocument", "word/document.xml")))
    z.writestr("word/_rels/document.xml.rels", rels(("rId1", "header", "header1.xml"), ("rId2", "footer", "footer1.xml"), ("rId3", "styles", "styles.xml")))
    z.writestr("word/_rels/header1.xml.rels", rels(("rId1", "image", "head.png")))
    z.writestr("word/_rels/footer1.xml.rels", rels(("rId1", "image", "strip.png")))
    z.writestr("word/styles.xml", f'{X}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Mangal"/><w:color w:val="232C52"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults></w:styles>')
    z.writestr("word/header1.xml", f'{X}<w:hdr {NS}><w:p>{picture(1, 3600000, 432000)}</w:p></w:hdr>')
    z.writestr("word/footer1.xml", f'{X}<w:ftr {NS}>{para(line, "<w:spacing w:after=\"120\"/>")}<w:p>{picture(2, 5760000, 217600, 85000)}</w:p></w:ftr>')
    z.writestr("word/document.xml", f'{X}<w:document {NS}><w:body>{para("[Date]")}{para("[Recipient name and address]")}{para("Dear [name],")}{para("Write your letter here.")}{para("Regards,")}{para(PERSON["Name"] or "[Your name]")}<w:sectPr><w:headerReference w:type="default" r:id="rId1"/><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="2200" w:right="1417" w:bottom="1900" w:left="1417" w:header="850" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>')
    z.write(tmp / "head.png", "word/head.png")
    z.write(tmp / "strip.png", "word/strip.png")

shutil.copy(HERE / "logo/horizontal-color.png", ROOT / "assets/email-logo.png")
# ---------- email signature ----------
img = f"{SITE_URL}/assets/email-logo.png" if SITE_URL else "logo/horizontal-color.png"
bits = [v or f"[{k}]" for k, v in CONTACT.items()] + [host(SITE_URL) or "[Website]"]
(HERE / "email-signature.html").write_text(f'''<!DOCTYPE html><meta charset="utf-8"><title>Email signature</title>
<!-- Open in a browser, select all, copy, paste into your email app's signature box. -->
<table cellpadding="0" cellspacing="0" style="font:14px/1.5 Arial,sans-serif;color:{INK}"><tr>
<td style="padding-right:20px;border-right:2px solid {SKY}"><img src="{img}" alt="{NAME}" height="34" style="display:block;height:34px"></td>
<td style="padding-left:20px"><b style="font-size:16px">{escape(PERSON["Name"] or "[Your name]")}</b><br>{escape(PERSON["Title"] or "[Your title]")}<br>{"<br>".join(map(escape, bits))}</td></tr></table>''')

shutil.rmtree(tmp, ignore_errors=True)
blank = [k for k, v in {**CONTACT, **PERSON, "SITE_URL": SITE_URL}.items() if not v]
print("built", len(jobs), "renders;", "DO NOT PRINT YET, blank: " + ", ".join(blank) if blank else "all details filled in")
