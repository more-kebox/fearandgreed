#!/usr/bin/env python3
"""Build the static pages for fearandgreed.property from data.json.

Run from anywhere:  python3 -I tools/build.py <repo folder>

Writes: index.html, <state>/index.html for each state, sitemap.xml, robots.txt,
og.png (share image, only if Pillow is installed). The pages still load
/data.json in the browser and redraw everything; the static text written here is
what search engines and link previews see before any script runs.
"""
import html
import json
import math
import os
import re
import sys
from datetime import date, datetime

SITE = "https://fearandgreed.property"
REG = {
    "au":  {"n": "Australia", "long": "Australia", "s": None, "cap": None},
    "nsw": {"n": "NSW", "long": "New South Wales", "s": "NSW", "cap": "Sydney"},
    "vic": {"n": "Victoria", "long": "Victoria", "s": "VIC", "cap": "Melbourne"},
    "qld": {"n": "Queensland", "long": "Queensland", "s": "QLD", "cap": "Brisbane"},
    "wa":  {"n": "WA", "long": "Western Australia", "s": "WA", "cap": "Perth"},
    "sa":  {"n": "SA", "long": "South Australia", "s": "SA", "cap": "Adelaide"},
    "tas": {"n": "Tasmania", "long": "Tasmania", "s": "TAS", "cap": "Hobart"},
    "act": {"n": "ACT", "long": "the ACT", "s": "ACT", "cap": "Canberra"},
    "nt":  {"n": "NT", "long": "the Northern Territory", "s": "NT", "cap": "Darwin"},
}
BANDS = [(20, "Extreme fear", "var(--xfear)", "#C8102E"), (39, "Fear", "var(--fear)", "#EF5B5B"),
         (60, "Neutral", "var(--neutral)", "#F0AE2E"), (79, "Greed", "var(--greed)", "#4DBA63"),
         (100, "Extreme greed", "var(--xgreed)", "#13894A")]
W = {"major": 3, "normal": 2, "minor": 1}


def jround(x):  # JavaScript Math.round
    return int(math.floor(x + 0.5))


def r1(x):
    return math.floor(x * 10 + 0.5) / 10


def clamp(v, a, b):
    return max(a, min(b, v))


def band(v):
    rv = jround(v)
    for b in BANDS:
        if rv <= b[0]:
            return b
    return BANDS[-1]


def dt(d):
    return datetime.strptime(d, "%Y-%m-%d").date()


def f_date(d):
    x = dt(d)
    return f"{x.strftime('%A')} {x.day} {x.strftime('%B %Y')}"


def f_short(d):
    x = dt(d)
    return f"{x.day} {x.strftime('%b')}"


def base_pts(a):
    return W.get(a.get("impact"), 2) * (2 if a.get("sentiment") == "pos" else -3)


def geo_w(a, rk):
    s = REG[rk]["s"]
    if not s:
        return 1
    g = a.get("geo") or {}
    if not g.get("level") or g.get("level") == "national":
        return 1
    return 1.5 if g.get("state") == s else 0.5


def cap_rate(sig, cap):
    if not sig:
        return None
    if not cap:
        return sig.get("clearanceRate")
    c = (sig.get("clearanceCities") or {}).get(cap)
    if c is not None:
        return float(c)
    if cap == "Brisbane" and sig.get("clearanceBrisbane") is not None:
        return float(sig["clearanceBrisbane"])
    return None


def build(days, auctions, rk):
    cap = REG[rk]["cap"]

    def week_for(d):
        best = None
        for a in auctions:
            gap = (dt(d) - dt(a["week"])).days
            if 0 <= gap <= 8 and (best is None or a["week"] > best["week"]):
                best = a
        return best

    prev = 50.0
    out = []
    for d in days:
        arts = d.get("articles") or []
        score = r1(sum(base_pts(a) * geo_w(a, rk) for a in arts))
        news = clamp(50 + score, 0, 100) if arts else None
        sig = d.get("signals")
        nat = cap_rate(sig, None)
        wk = week_for(d["date"]) if (nat is not None and cap) else None
        if wk and wk["cities"].get(cap) is not None:
            own = float(wk["cities"][cap])
        else:
            own = cap_rate(sig, cap) if nat is not None else None
        cr = own if own is not None else nat
        ci = None if cr is None else clamp((cr - 40) * 2.5, 0, 100)
        s = w = 0.0
        if news is not None:
            s += news; w += 1
        if ci is not None:
            s += ci * 0.25; w += 0.25
        comp = s / w if w else None
        exact = prev if comp is None else clamp(prev * 0.7 + comp * 0.3, 0, 100)
        out.append({"date": d["date"], "day": d, "score": score, "news": news, "exact": exact,
                    "idx": jround(exact), "prev": jround(prev), "prevExact": prev,
                    "neg": sum(1 for a in arts if a.get("sentiment") != "pos"),
                    "pos": sum(1 for a in arts if a.get("sentiment") == "pos")})
        prev = exact
    return out


def set_inner(page, el_id, inner):
    pat = re.compile(r'(<(\w+)\b[^>]*\bid="' + re.escape(el_id) + r'"[^>]*>)(.*?)(</\2>)', re.S)
    page, n = pat.subn(lambda m: m.group(1) + inner + m.group(4), page, count=1)
    assert n == 1, el_id
    return page


def add_attr(page, needle, attr):
    assert needle in page, needle
    return page.replace(needle, needle[:-1] + " " + attr + ">", 1)


def esc(x):
    return html.escape(str(x), quote=True)


def region_title(rk):
    return {"au": "Australian", "act": "Canberra", "nt": "Northern Territory"}.get(rk, REG[rk]["long"])


def render(template, rk, ALL, days):
    R = REG[rk]
    H = ALL[rk]
    r = H[-1]
    b = band(r["exact"])
    p = template.replace('data-region="au"', f'data-region="{rk}"', 1)

    # ---- head ----
    if rk == "au":
        title = "Property Fear & Greed Index: Australian property market sentiment today"
        url = SITE + "/"
        desc = (f"Australian property sentiment today: {r['idx']}/100 ({b[1]}). A daily fear and greed index "
                f"for the Australian housing market, scored from property news and auction clearance rates. "
                f"Updated every weekday morning.")
    else:
        name = {"act": "ACT", "nt": "Northern Territory"}.get(rk, R["long"])
        title = f"{name} Property Fear & Greed Index: {R['cap']} property market sentiment today"
        url = f"{SITE}/{rk}/"
        desc = (f"{R['long'][0].upper() + R['long'][1:]} property sentiment today: {r['idx']}/100 ({b[1]}). "
                f"A daily fear and greed index for the {R['cap']} and {R['s']} housing market, scored from "
                f"property news and auction results. Updated every weekday.")
    head = "\n".join([
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        f'<link rel="canonical" href="{url}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Property Fear &amp; Greed Index">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
        f'<meta property="og:image" content="{SITE}/og.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:image" content="{SITE}/og.png">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="manifest" href="/manifest.webmanifest">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
        '<meta name="theme-color" content="#2B3440">',
        '<meta name="apple-mobile-web-app-capable" content="yes">',
        '<meta name="mobile-web-app-capable" content="yes">',
        '<meta name="apple-mobile-web-app-title" content="Fear &amp; Greed">',
    ])
    p = p.replace("<!--SEO-HEAD-->", head, 1)

    ld = {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": title, "description": desc, "url": url,
        "creator": {"@type": "Organization", "name": "KeBox", "description": "Your property dashboard"},
        "isAccessibleForFree": True,
        "temporalCoverage": f"{days[0]['date']}/{days[-1]['date']}",
        "dateModified": days[-1]["date"],
        "spatialCoverage": {"@type": "Place", "name": "Australia" if rk == "au" else R["long"].replace("the ", "") + ", Australia"},
        "keywords": ["property market sentiment", "fear and greed index", "Australian housing market",
                     "auction clearance rates", "property market today"] + ([] if rk == "au" else [f"{R['cap']} property market"]),
        "variableMeasured": "Property Fear & Greed Index (0 = extreme fear, 100 = extreme greed)",
        "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "/data.json"},
    }
    p = p.replace("<!--JSON-LD-->", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>", 1)

    # ---- hero text ----
    lower = b[1].lower()
    p = set_inner(p, "headline", esc(f"{region_title(rk)} property sentiment is in {lower}"))
    p = set_inner(p, "asof", esc(f"Latest reading {f_date(r['date'])}, from {r['neg'] + r['pos']} stories scored that morning."))
    p = set_inner(p, "eyebrow", esc("Market pulse · " + R["n"]))
    p = set_inner(p, "mood", esc(b[1]))
    p = add_attr(p, '<div class="mood" id="mood">', f'style="color:{b[2]}"')
    p = set_inner(p, "reading", str(r["idx"]))
    p = add_attr(p, '<div class="pulse" role="group" aria-label="Today\'s reading">', f'style="--kc:{b[2]};--bc:{b[2]}"')
    p = add_attr(p, '<div class="knob" id="knob">', f'style="left:{r["exact"]:.1f}%"')
    ch = r["idx"] - r["prev"]
    move = f"Unchanged at {r['idx']}." if ch == 0 else f"{'Down' if ch < 0 else 'Up'} {abs(ch)} from {r['prev']}."
    pull = ""
    if r["news"] is not None:
        pull = (" The latest news pulled sentiment lower." if r["news"] < r["prevExact"] - .5 else
                " The latest news lifted sentiment." if r["news"] > r["prevExact"] + .5 else
                " The latest news was in line with recent mood.")
    p = set_inner(p, "note", esc(move + pull))

    def back(n):
        return H[max(0, len(H) - 1 - n)]

    def tile(lbl, row_exact):
        bb = band(row_exact)
        return f'<div><small>{esc(lbl)}</small><b style="color:{bb[2]}">{jround(row_exact)}</b><em style="color:{bb[2]}">{bb[1]}</em></div>'

    avg = sum(x["exact"] for x in H) / len(H)
    p = set_inner(p, "hist", tile("Previous day", back(1)["exact"]) + tile("1 week ago", back(5)["exact"]) +
                  tile("1 month ago", back(21)["exact"]) + tile("Average since " + f_short(H[0]["date"]), avg))

    # ---- state tiles (real links, good for search engines too) ----
    tiles = []
    for k, RR in REG.items():
        h = ALL[k]
        rr = h[-1]
        bb = band(rr["exact"])
        wch = rr["idx"] - h[max(0, len(h) - 6)]["idx"]
        wk = "flat" if wch == 0 else ("▲ " if wch > 0 else "▼ ") + str(abs(wch))
        href = "/" if k == "au" else f"/{k}/"
        cur = ' aria-current="page"' if k == rk else ""
        tiles.append(f'<a class="st" href="{href}"{cur}><small>{esc(RR["n"])}</small><b style="color:{bb[2]}">{rr["idx"]}</b>'
                     f'<em style="color:{bb[2]}">{bb[1]}</em><small>Week {wk}</small><i><span style="width:{rr["exact"]:.1f}%;background:{bb[2]}"></span></i></a>')
    p = set_inner(p, "sgrid", "".join(tiles))
    n_arts = sum(len(d.get("articles") or []) for d in days)
    p = set_inner(p, "foot", esc(f"Data runs {f_short(H[0]['date'])} to {f_date(r['date'])} · {len(H)} trading days · {n_arts} stories scored."))
    return p


def og_image(repo, ALL):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        print("Pillow not installed: og.png left as it is")
        return
    fonts = os.path.join(repo, "tools", "fonts")
    F = lambda name, size: ImageFont.truetype(os.path.join(fonts, name), size)
    r = ALL["au"][-1]
    b = band(r["exact"])
    img = Image.new("RGB", (1200, 630), "#FFFFFF")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1200, 630], fill="#F5F6F8")
    # dark pulse card
    d.rounded_rectangle([600, 70, 1130, 560], radius=36, fill="#2B3440")
    d.text((640, 110), "Market pulse · Australia", font=F("Inter-SemiBold.otf", 28), fill="#FF8A9B")
    d.text((640, 150), b[1], font=F("Inter-ExtraBold.otf", 72), fill=b[3])
    num = str(r["idx"])
    d.rounded_rectangle([860, 250, 1090, 370], radius=24, fill="#36414F", outline=b[3], width=3)
    nf = F("Inter-ExtraBold.otf", 84)
    tw = d.textlength(num, font=nf)
    d.text((1010 - tw, 258), num, font=nf, fill="#FFFFFF")
    d.text((1018, 322), "/100", font=F("Inter-SemiBold.otf", 22), fill="#B9C1CB")
    # gradient bar
    x0, x1, y = 650, 1080, 430
    stops = [(0, (200, 16, 46)), (.22, (239, 91, 91)), (.5, (240, 174, 46)), (.78, (77, 186, 99)), (1, (19, 137, 74))]
    for x in range(x0, x1):
        t = (x - x0) / (x1 - x0)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                u = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                c = tuple(int(stops[i][1][j] + (stops[i + 1][1][j] - stops[i][1][j]) * u) for j in range(3))
                break
        d.line([(x, y), (x, y + 18)], fill=c)
    kx = x0 + (x1 - x0) * r["exact"] / 100
    d.ellipse([kx - 20, y - 11, kx + 20, y + 29], fill="#2B3440", outline=b[3], width=6)
    d.text((650, 470), "Extreme fear", font=F("Inter-SemiBold.otf", 22), fill="#EF5B5B")
    eg = "Extreme greed"
    egf = F("Inter-SemiBold.otf", 22)
    d.text((1080 - d.textlength(eg, font=egf), 470), eg, font=egf, fill="#4DBA63")
    # left text
    d.text((70, 90), "Property Fear & Greed", font=F("Inter-ExtraBold.otf", 30), fill="#E4002B")
    tf = F("Inter-ExtraBold.otf", 58)
    for i, line in enumerate(["How does", "Australia feel", "about property", "today?"]):
        d.text((70, 160 + i * 68), line, font=tf, fill="#2B3440")
    d.text((70, 470), f"Updated {f_date(r['date'])}", font=F("Inter-Regular.otf", 24), fill="#626C78")
    d.text((70, 510), "fearandgreed.property", font=F("Inter-SemiBold.otf", 26), fill="#2B3440")
    img.save(os.path.join(repo, "og.png"), optimize=True)


def main():
    repo = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    data = json.load(open(os.path.join(repo, "data.json"), encoding="utf-8"))
    days = sorted([d for d in data["days"] if d.get("date")], key=lambda d: d["date"])
    auctions = sorted(data.get("auctions", []), key=lambda a: a["week"])
    template = open(os.path.join(repo, "tools", "template.html"), encoding="utf-8").read()
    ALL = {k: build(days, auctions, k) for k in REG}
    for k in REG:
        page = render(template, k, ALL, days)
        path = os.path.join(repo, "index.html") if k == "au" else os.path.join(repo, k, "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(page)
    last = days[-1]["date"]
    urls = [SITE + "/"] + [f"{SITE}/{k}/" for k in REG if k != "au"]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{u}</loc><lastmod>{last}</lastmod><changefreq>daily</changefreq><priority>{'1.0' if u == SITE + '/' else '0.8'}</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(repo, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    open(os.path.join(repo, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /social/\n\nSitemap: {SITE}/sitemap.xml\n")
    og_image(repo, ALL)
    print("built", len(REG), "pages; latest", last, "; national", ALL["au"][-1]["idx"],
          "; states", {k: ALL[k][-1]["idx"] for k in REG if k != "au"})


if __name__ == "__main__":
    main()
