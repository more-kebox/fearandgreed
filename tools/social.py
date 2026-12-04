#!/usr/bin/env python3
"""Make the day's social post pack for Property Fear & Greed.

Run:  python3 -I tools/social.py <repo folder> [YYYY-MM-DD]

Reads data.json, works out which posts today gets (a Story every weekday, a feed
post Mon/Wed/Thu/Fri, plus alerts on band changes, new lows/highs and the first
weekday of a month), draws the images into social/, and writes social/today.json
with the facts and a plain draft caption for each post. The daily scan then
rewrites the captions in fresh words, following tools/social-guide.md.
"""
import json
import os
import sys
import textwrap
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

INK = "#2B3440"
MUTED = "#626C78"
SOFT = "#F5F6F8"
CARD = "#FFFFFF"
LINE = "#E1E4E9"
ACCENT = "#E4002B"
DARK = "#2B3440"
DARK2 = "#36414F"
DMUTED = "#B9C1CB"
STATES = ["nsw", "vic", "qld", "wa", "sa", "tas", "act", "nt"]
CITY_ORDER = ["Sydney", "Melbourne", "Brisbane", "Adelaide", "Perth", "Canberra", "Hobart", "Darwin"]
GRAD = [(0, (200, 16, 46)), (.22, (239, 91, 91)), (.5, (240, 174, 46)), (.78, (77, 186, 99)), (1, (19, 137, 74))]

REPO = None


def F(weight, size):
    name = {"r": "Inter-Regular.otf", "s": "Inter-SemiBold.otf", "x": "Inter-ExtraBold.otf"}[weight]
    return ImageFont.truetype(os.path.join(REPO, "tools", "fonts", name), size)


def hexc(band):
    return band[3]


def clr_colour(v):
    return "#EF5B5B" if v < 50 else ("#13894A" if v > 60 else "#F0AE2E")


def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def gauge(d, x0, x1, y, h, value, ring_fill, ring_col):
    for x in range(int(x0), int(x1)):
        t = (x - x0) / (x1 - x0)
        for i in range(len(GRAD) - 1):
            if GRAD[i][0] <= t <= GRAD[i + 1][0]:
                u = (t - GRAD[i][0]) / (GRAD[i + 1][0] - GRAD[i][0])
                c = tuple(int(GRAD[i][1][j] + (GRAD[i + 1][1][j] - GRAD[i][1][j]) * u) for j in range(3))
                break
        d.line([(x, y), (x, y + h)], fill=c)
    r = h * 1.15
    kx = x0 + (x1 - x0) * value / 100
    d.ellipse([kx - r, y + h / 2 - r, kx + r, y + h / 2 + r], fill=ring_fill, outline=ring_col, width=max(4, int(h / 3)))


def sparkline(d, box, values, colour, bands=True):
    x0, y0, x1, y1 = box
    if bands:
        for lo, hi, col in [(0, 20, (200, 16, 46)), (20, 40, (239, 91, 91)), (40, 60, (240, 174, 46)), (60, 80, (77, 186, 99)), (80, 100, (19, 137, 74))]:
            ya, yb = y1 - (y1 - y0) * hi / 100, y1 - (y1 - y0) * lo / 100
            d.rectangle([x0, ya, x1, yb], fill=tuple(int(255 - (255 - c) * 0.10) for c in col))
    n = len(values)
    pts = [(x0 + (x1 - x0) * i / max(1, n - 1), y1 - (y1 - y0) * v / 100) for i, v in enumerate(values)]
    d.line(pts, fill=colour, width=6, joint="curve")
    lx, ly = pts[-1]
    d.ellipse([lx - 12, ly - 12, lx + 12, ly + 12], fill=colour, outline="#FFFFFF", width=4)


def frame(kind_label):
    img = Image.new("RGB", (1080, 1350), SOFT)
    d = ImageDraw.Draw(img)
    # header
    d.arc([60, 64, 116, 120], 180, 360, fill=ACCENT, width=8)
    d.line([(88, 92), (74, 74)], fill=INK, width=6)
    d.text((132, 64), "Property Fear & Greed", font=F("x", 34), fill=INK)
    f = F("s", 26)
    w = d.textlength(kind_label, font=f)
    d.rounded_rectangle([1020 - w - 40, 60, 1020, 110], radius=25, fill=ACCENT)
    d.text((1020 - w - 20, 69), kind_label, font=f, fill="#FFFFFF")
    # footer
    d.line([(60, 1240), (1020, 1240)], fill=LINE, width=2)
    d.text((60, 1262), "fearandgreed.property", font=F("s", 30), fill=INK)
    logo_p = os.path.join(REPO, "kebox-logo.png")
    if os.path.exists(logo_p):
        lg = Image.open(logo_p).convert("RGBA")
        lh = 44
        lg = lg.resize((int(lg.width * lh / lg.height), lh), Image.LANCZOS)
        by = F("r", 24)
        bw = d.textlength("by", font=by)
        lx = 1020 - lg.width
        d.text((lx - bw - 12, 1270), "by", font=by, fill=MUTED)
        img.paste(lg, (lx, 1258), lg)
    return img, d


def story_img(ctx, path):
    r, b = ctx["r"], ctx["b"]
    img = Image.new("RGB", (1080, 1920), DARK)
    d = ImageDraw.Draw(img)
    d.text((80, 260), "PROPERTY FEAR & GREED", font=F("x", 34), fill="#FF8A9B")
    d.text((80, 310), B.f_date(r["date"]), font=F("r", 34), fill=DMUTED)
    d.text((80, 420), "Australia today", font=F("s", 44), fill="#FFFFFF")
    d.text((80, 480), b[1], font=F("x", 150), fill=hexc(b))
    num = str(r["idx"])
    nf = F("x", 300)
    d.text((80, 640), num, font=nf, fill="#FFFFFF")
    nw = d.textlength(num, font=nf)
    d.text((100 + nw, 860), "/100", font=F("s", 54), fill=DMUTED)
    gauge(d, 100, 980, 1040, 30, r["exact"], DARK, hexc(b))
    d.text((80, 1100), "Extreme fear", font=F("s", 30), fill="#EF5B5B")
    eg = F("s", 30)
    d.text((1000 - d.textlength("Extreme greed", font=eg), 1100), "Extreme greed", font=eg, fill="#4DBA63")
    ch = r["idx"] - r["prev"]
    chs = "Unchanged since yesterday" if ch == 0 else f"{'▼' if ch < 0 else '▲'} {abs(ch)} since yesterday"
    d.text((80, 1190), chs, font=F("s", 44), fill="#FFFFFF")
    top = ctx.get("top_today")
    if top:
        d.rounded_rectangle([80, 1290, 1000, 1610], radius=32, fill=DARK2)
        d.text((120, 1320), "What moved it", font=F("s", 30), fill="#FF8A9B")
        lines = wrap(d, top["summary"], F("r", 36), 820)[:4]
        for i, ln in enumerate(lines):
            d.text((120, 1370 + i * 48), ln, font=F("r", 36), fill="#FFFFFF")
        d.text((120, 1370 + len(lines) * 48 + 14), "via " + top["source"], font=F("r", 28), fill=DMUTED)
    d.text((80, 1700), "fearandgreed.property", font=F("s", 36), fill="#FFFFFF")
    img.save(path, optimize=True)


def auction_img(ctx, path):
    a = ctx["auction"]
    img, d = frame("AUCTION MONDAY")
    d.text((60, 160), "Auction clearance rates", font=F("x", 60), fill=INK)
    d.text((60, 240), f"Weekend ending {B.f_short(a['week'])} · Cotality preliminary", font=F("r", 30), fill=MUTED)
    d.text((60, 300), f"{a['combined']:.1f}%", font=F("x", 150), fill=clr_colour(a["combined"]))
    d.text((60, 470), "Combined capitals", font=F("s", 34), fill=INK)
    p = ctx.get("auction_prev")
    if p:
        diff = a["combined"] - p["combined"]
        d.text((60, 515), f"{'▲' if diff >= 0 else '▼'} {abs(diff):.1f} pts on the week before", font=F("r", 30), fill=MUTED)
    cities = sorted(a["cities"].items(), key=lambda kv: -kv[1])
    x0, x1, y = 300, 960, 600
    bal = x0 + (x1 - x0) * 0.6 / 0.8
    rows = len(cities)
    step = min(90, 560 // max(1, rows))
    for name, v in cities:
        d.text((60, y + 6), name, font=F("s", 34), fill=INK)
        d.rounded_rectangle([x0, y + 8, x1, y + 52], radius=12, fill="#E9ECF0")
        w = (x1 - x0) * min(v, 80) / 80
        d.rounded_rectangle([x0, y + 8, x0 + max(24, w), y + 52], radius=12, fill=clr_colour(v))
        vs = f"{v:.1f}%"
        vf = F("x", 32)
        tx = x0 + w + 14
        if tx + d.textlength(vs, font=vf) > x1 + 60:
            tx = x0 + w - d.textlength(vs, font=vf) - 14
            d.text((tx, y + 12), vs, font=vf, fill="#FFFFFF")
        else:
            d.text((tx, y + 12), vs, font=vf, fill=INK)
        y += step
    d.line([(bal, 590), (bal, y)], fill=INK, width=3)
    d.text((bal - 60, y + 6), "60% = balanced", font=F("r", 24), fill=MUTED)
    missing = [c for c in CITY_ORDER if c not in a["cities"]]
    if missing:
        d.text((60, 1180), "No rate published (too few auctions): " + ", ".join(missing), font=F("r", 24), fill=MUTED)
    img.save(path, optimize=True)


def moved_img(ctx, path):
    m = ctx["moved"]
    img, d = frame("WHAT MOVED IT")
    d.text((60, 160), "The story that", font=F("x", 64), fill=INK)
    d.text((60, 236), "moved the market", font=F("x", 64), fill=INK)
    d.text((60, 330), f"Biggest mover this week · {B.f_date(m['date'])}", font=F("r", 30), fill=MUTED)
    d.rounded_rectangle([60, 400, 1020, 960], radius=36, fill=CARD, outline=LINE, width=2)
    pts = m["points"]
    pc = "#EF5B5B" if pts < 0 else "#4DBA63"
    pf = F("x", 110)
    ps = ("−" if pts < 0 else "+") + str(abs(int(pts)))
    d.text((100, 430), ps, font=pf, fill=pc)
    d.text((100 + d.textlength(ps, font=pf) + 20, 490), f"points · {m['impact']} impact", font=F("s", 30), fill=MUTED)
    lines = wrap(d, m["summary"], F("s", 42), 860)[:6]
    for i, ln in enumerate(lines):
        d.text((100, 590 + i * 58), ln, font=F("s", 42), fill=INK)
    d.text((100, 900), "via " + m["source"], font=F("r", 28), fill=MUTED)
    wk = m["week"]
    d.text((60, 1010), "This week's news", font=F("s", 34), fill=INK)
    cells = [(str(wk["neg"]), "bad stories", "#EF5B5B"), (str(wk["pos"]), "good stories", "#4DBA63"),
             (("−" if wk["net"] < 0 else "+") + str(abs(int(round(wk["net"])))), "net points", "#EF5B5B" if wk["net"] < 0 else "#4DBA63")]
    for i, (v, l, c) in enumerate(cells):
        x = 60 + i * 330
        d.text((x, 1055), v, font=F("x", 96), fill=c)
        d.text((x, 1170), l, font=F("s", 30), fill=MUTED)
    img.save(path, optimize=True)


def state_img(ctx, path):
    s = ctx["spot"]
    k, R, H = s["key"], B.REG[s["key"]], s["hist"]
    r = H[-1]
    b = B.band(r["exact"])
    img, d = frame("STATE SPOTLIGHT")
    name = {"act": "the ACT", "nt": "the Northern Territory"}.get(k, R["long"])
    d.text((60, 160), "State Spotlight", font=F("s", 34), fill=MUTED)
    title = {"act": "ACT", "nt": "Northern Territory"}.get(k, R["long"])
    tf = F("x", 84 if len(title) < 14 else 64)
    d.text((60, 205), title, font=tf, fill=INK)
    d.text((60, 330), str(r["idx"]), font=F("x", 200), fill=hexc(b))
    d.text((60, 560), b[1], font=F("x", 56), fill=hexc(b))
    nat = ctx["r"]["idx"]
    diff = r["idx"] - nat
    d.text((520, 360), f"{'Above' if diff > 0 else 'Below' if diff < 0 else 'Level with'} the national", font=F("s", 34), fill=INK)
    d.text((520, 405), f"reading ({nat}){' by ' + str(abs(diff)) if diff else ''}", font=F("s", 34), fill=INK)
    wk = r["idx"] - H[max(0, len(H) - 6)]["idx"]
    d.text((520, 470), f"{'▲' if wk > 0 else '▼' if wk < 0 else '■'} {abs(wk) if wk else 'Flat'} on last week", font=F("r", 32), fill=MUTED)
    d.text((520, 515), s["rank"], font=F("r", 32), fill=MUTED)
    vals = [x["exact"] for x in H[-30:]]
    d.text((60, 670), f"Last {len(vals)} trading days", font=F("s", 30), fill=MUTED)
    sparkline(d, (60, 720, 1020, 1060), vals, hexc(b))
    cr = s.get("capital_rate")
    if cr:
        d.text((60, 1100), f"{R['cap']} clearance rate: {cr['v']:.1f}%", font=F("s", 40), fill=clr_colour(cr["v"]))
        d.text((60, 1155), f"Weekend ending {B.f_short(cr['week'])} · Cotality", font=F("r", 28), fill=MUTED)
    else:
        d.text((60, 1100), f"{R['cap']} rarely holds enough auctions for", font=F("r", 32), fill=MUTED)
        d.text((60, 1145), "a published clearance rate.", font=F("r", 32), fill=MUTED)
    img.save(path, optimize=True)


def week_img(ctx, path):
    r = ctx["r"]
    H = ctx["ALL"]["au"]
    wk = H[max(0, len(H) - 6)]
    b, bw = B.band(r["exact"]), B.band(wk["exact"])
    img, d = frame("WEEKLY WRAP")
    d.text((60, 160), "The week in", font=F("x", 64), fill=INK)
    d.text((60, 236), "Fear & Greed", font=F("x", 64), fill=INK)
    d.text((60, 330), f"Week ending {B.f_date(r['date'])}", font=F("r", 30), fill=MUTED)
    d.text((60, 390), "Australia", font=F("s", 32), fill=MUTED)
    d.text((60, 430), str(wk["idx"]), font=F("x", 120), fill=hexc(bw))
    d.text((240, 450), "→", font=F("x", 90), fill=MUTED)
    d.text((370, 430), str(r["idx"]), font=F("x", 120), fill=hexc(b))
    ch = r["idx"] - wk["idx"]
    d.text((580, 470), f"{'▲' if ch > 0 else '▼' if ch < 0 else '■'} {abs(ch) if ch else 'Flat'} this week", font=F("s", 40), fill=INK)
    d.text((580, 520), b[1], font=F("s", 34), fill=hexc(b))
    d.text((60, 620), "States, most fearful first", font=F("s", 32), fill=MUTED)
    rows = sorted(((k, ctx["ALL"][k][-1]) for k in STATES), key=lambda kv: kv[1]["exact"])
    y = 670
    for k, rr in rows:
        nm = {"nsw": "NSW", "act": "ACT", "nt": "NT", "wa": "WA", "sa": "SA"}.get(k, B.REG[k]["long"])
        bb = B.band(rr["exact"])
        d.text((60, y + 4), nm, font=F("s", 34), fill=INK)
        x0, x1 = 300, 900
        d.rounded_rectangle([x0, y + 10, x1, y + 46], radius=10, fill="#E9ECF0")
        d.rounded_rectangle([x0, y + 10, x0 + (x1 - x0) * rr["exact"] / 100, y + 46], radius=10, fill=hexc(bb))
        d.text((925, y + 2), str(rr["idx"]), font=F("x", 38), fill=hexc(bb))
        y += 66
    img.save(path, optimize=True)


def alert_img(ctx, path):
    al = ctx["alert"]
    r, b = ctx["r"], ctx["b"]
    img, d = frame("ALERT")
    d.text((60, 190), al["title"], font=F("s", 40), fill=MUTED)
    word = b[1].upper()
    size = 190 if len(word) <= 7 else 130
    d.text((60, 260), word, font=F("x", size), fill=hexc(b))
    d.text((60, 520), str(r["idx"]), font=F("x", 260), fill=INK)
    gauge(d, 80, 1000, 900, 34, r["exact"], SOFT, hexc(b))
    lines = wrap(d, al["line"], F("s", 40), 940)
    for i, ln in enumerate(lines[:3]):
        d.text((60, 1000 + i * 56), ln, font=F("s", 40), fill=INK)
    img.save(path, optimize=True)


def month_img(ctx, path):
    m = ctx["month"]
    vals = [x["exact"] for x in m["rows"]]
    b0, b1 = B.band(vals[0]), B.band(vals[-1])
    img, d = frame("MONTH IN REVIEW")
    d.text((60, 160), f"{m['name']} in", font=F("x", 64), fill=INK)
    d.text((60, 236), "Fear & Greed", font=F("x", 64), fill=INK)
    d.text((60, 340), str(B.jround(vals[0])), font=F("x", 120), fill=hexc(b0))
    d.text((250, 360), "→", font=F("x", 90), fill=MUTED)
    d.text((380, 340), str(B.jround(vals[-1])), font=F("x", 120), fill=hexc(b1))
    d.text((620, 380), f"Low {B.jround(min(vals))} · High {B.jround(max(vals))}", font=F("s", 36), fill=INK)
    sparkline(d, (60, 540, 1020, 1060), vals, hexc(b1))
    d.text((60, 1100), f"{len(vals)} trading days · {m['stories']} stories scored", font=F("r", 30), fill=MUTED)
    img.save(path, optimize=True)


def summary_of(a, n=170):
    s = (a.get("summary") or a.get("title") or "").strip()
    return s if len(s) <= n else textwrap.shorten(s, n, placeholder="…")


def main():
    global REPO
    REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    data = json.load(open(os.path.join(REPO, "data.json"), encoding="utf-8"))
    days = sorted([d for d in data["days"] if d.get("date")], key=lambda d: d["date"])
    auctions = sorted(data.get("auctions", []), key=lambda a: a["week"])
    ALL = {k: B.build(days, auctions, k) for k in B.REG}
    H = ALL["au"]
    want = sys.argv[2] if len(sys.argv) > 2 else H[-1]["date"]
    i = max(j for j, x in enumerate(H) if x["date"] <= want)
    for k in ALL:
        ALL[k] = ALL[k][: i + 1]
    H = ALL["au"]
    r = H[-1]
    today = B.dt(r["date"])
    wd = today.weekday()  # 0 Mon
    b = B.band(r["exact"])
    ctx = {"r": r, "b": b, "ALL": ALL}

    def pts(a):
        return B.base_pts(a)

    arts = r["day"].get("articles") or []
    if arts:
        a = max(arts, key=lambda a: abs(pts(a)))
        ctx["top_today"] = {"summary": summary_of(a, 150), "source": a.get("source", "")}

    out = os.path.join(REPO, "social")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".png"):
            os.remove(os.path.join(out, f))
    posts = []
    stamp = r["date"].replace("-", "")

    def add(pid, kind, label, size, facts, caption, render):
        fn = f"{pid}-{stamp}.png"
        render(ctx, os.path.join(out, fn))
        posts.append({"id": pid, "kind": kind, "label": label, "image": fn, "size": size,
                      "facts": facts, "caption": caption, "hashtags": "", "alt": "", "sticker": ""})

    ch = r["idx"] - r["prev"]
    add("story", "story", "Instagram Story (every weekday)", "1080x1920",
        {"date": r["date"], "reading": r["idx"], "band": b[1], "change_since_yesterday": ch,
         "top_story": ctx.get("top_today")},
        f"{r['idx']}/100, {b[1].lower()}. " + (f"{'Down' if ch < 0 else 'Up'} {abs(ch)} since yesterday." if ch else "Unchanged since yesterday."),
        story_img)

    if wd == 0 and auctions:
        a = auctions[-1]
        if (today - B.dt(a["week"])).days <= 2:
            ctx["auction"] = a
            ctx["auction_prev"] = auctions[-2] if len(auctions) > 1 else None
            add("auction", "feed", "Auction Monday (feed: Instagram, LinkedIn)", "1080x1350",
                {"weekend_ending": a["week"], "combined": a["combined"], "cities": a["cities"],
                 "previous_combined": ctx["auction_prev"]["combined"] if ctx["auction_prev"] else None, "source": "Cotality"},
                f"Auction Monday: {a['combined']:.1f}% of auctions cleared across the capitals.", auction_img)

    if wd == 2:
        best = None
        for x in H[-5:]:
            for a in x["day"].get("articles") or []:
                if best is None or abs(pts(a)) > abs(pts(best[1])):
                    best = (x, a)
        if best:
            x, a = best
            wk5 = H[-5:]
            ctx["moved"] = {"week": {"neg": sum(y["neg"] for y in wk5), "pos": sum(y["pos"] for y in wk5), "net": sum(y["score"] for y in wk5)},
                            "date": x["date"], "summary": summary_of(a, 230), "source": a.get("source", ""),
                            "points": pts(a), "impact": a.get("impact", "normal"), "before": x["prevExact"], "after": x["exact"]}
            add("moved", "feed", "The Story That Moved It (feed: Instagram, LinkedIn)", "1080x1350",
                {k: v for k, v in ctx["moved"].items()} | {"title": a.get("title"), "url": a.get("url")},
                f"The story that moved the market this week: {ctx['moved']['summary']}", moved_img)

    if wd == 3:
        k = STATES[today.isocalendar()[1] % 8]
        sh = ALL[k]
        rank = sorted(STATES, key=lambda s: ALL[s][-1]["exact"]).index(k) + 1
        cr = None
        cap = B.REG[k]["cap"]
        for a in reversed(auctions):
            if a["cities"].get(cap) is not None:
                cr = {"v": float(a["cities"][cap]), "week": a["week"]}
                break
        ctx["spot"] = {"key": k, "hist": sh, "rank": rank, "capital_rate": cr}
        ctx["spot"]["rank"] = {1: "Most fearful of 8 states", 8: "Least fearful of 8 states", 2: "2nd most fearful of 8", 3: "3rd most fearful of 8"}.get(rank, f"{rank}th most fearful of 8")
        add("state", "feed", f"State Spotlight: {B.REG[k]['long']} (feed: Instagram, Facebook)", "1080x1350",
            {"state": B.REG[k]["long"], "reading": sh[-1]["idx"], "band": B.band(sh[-1]["exact"])[1],
             "national": r["idx"], "rank_for_fear": ctx["spot"]["rank"],
             "week_change": sh[-1]["idx"] - sh[max(0, len(sh) - 6)]["idx"], "capital": cap,
             "capital_clearance": cr, "page": f"https://fearandgreed.property/{k}/"},
            f"State Spotlight: {B.REG[k]['long']} sits at {sh[-1]['idx']}/100.", state_img)

    if wd == 4:
        wk = H[max(0, len(H) - 6)]
        board = sorted(((B.REG[k]["long"], ALL[k][-1]["idx"]) for k in STATES), key=lambda kv: kv[1])
        add("week", "feed", "The Week in Fear & Greed (feed: Instagram, LinkedIn, Facebook)", "1080x1350",
            {"week_ending": r["date"], "national_now": r["idx"], "national_week_ago": wk["idx"], "band": b[1],
             "states_most_fearful_first": board},
            f"The week in Fear & Greed: {wk['idx']} → {r['idx']}.", week_img)

    # alerts
    prev_band = B.band(r["prevExact"])[1] if len(H) > 1 else b[1]
    past = [x["exact"] for x in H[:-1]]
    alert = None
    if len(H) > 1 and prev_band != b[1]:
        alert = {"title": "Band change", "line": f"Australian property sentiment has moved from {prev_band.lower()} to {b[1].lower()}."}
    elif past and r["exact"] < min(past) and r["idx"] < B.jround(min(past)):
        alert = {"title": "New low", "line": f"The lowest reading since the index began on {B.f_short(H[0]['date'])}."}
    elif past and r["exact"] > max(past) and r["idx"] > B.jround(max(past)):
        alert = {"title": "New high", "line": f"The highest reading since the index began on {B.f_short(H[0]['date'])}."}
    if alert:
        ctx["alert"] = alert
        add("alert", "feed", f"Alert: {alert['title']} (feed: all platforms)", "1080x1350",
            {"type": alert["title"], "reading": r["idx"], "band": b[1], "previous_band": prev_band},
            alert["line"], alert_img)

    # month in review on the first trading day of a month
    if len(H) > 1 and B.dt(H[-2]["date"]).month != today.month:
        last_m = B.dt(H[-2]["date"])
        rows = [x for x in H[:-1] if B.dt(x["date"]).month == last_m.month and B.dt(x["date"]).year == last_m.year]
        if len(rows) >= 5:
            ctx["month"] = {"name": last_m.strftime("%B"), "rows": rows,
                            "stories": sum(len(x["day"].get("articles") or []) for x in rows)}
            add("month", "feed", f"Month in review: {last_m.strftime('%B')} (feed: all platforms)", "1080x1350",
                {"month": last_m.strftime("%B %Y"), "start": rows[0]["idx"], "end": rows[-1]["idx"],
                 "low": B.jround(min(x["exact"] for x in rows)), "high": B.jround(max(x["exact"] for x in rows))},
                f"{last_m.strftime('%B')} in Fear & Greed.", month_img)

    pack = {"date": r["date"], "weekday": today.strftime("%A"), "reading": r["idx"], "band": b[1],
            "states": {k: ALL[k][-1]["idx"] for k in STATES}, "captions_written": False, "posts": posts}
    json.dump(pack, open(os.path.join(out, "today.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("pack", r["date"], today.strftime("%A"), [p["id"] for p in posts])


if __name__ == "__main__":
    main()
