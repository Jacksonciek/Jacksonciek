"""Draw animated GitHub stats as self-contained SVGs. Standard library only.

Usage: GITHUB_TOKEN=... python stats.py <login> <output dir>
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape

INK, LINE, TILE = "#0B1424", "#24395A", "#14223B"
AMB, COR, SKY, TXT, MUT = "#FFB84D", "#FF7A59", "#6CB8FF", "#F3F6FB", "#A9B8CF"
FONT = "font-family:'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
QUERY = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){totalCount nodes{primaryLanguage{name}}}
  contributionsCollection{totalCommitContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def streaks(counts):
    """Current and longest run of active days. A quiet today does not end the current run."""
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for c in reversed(counts[:-1] if counts and not counts[-1] else counts):
        if not c:
            break
        current += 1
    return current, longest


def text(x, y, s, size=20, fill=MUT, weight=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def svg(w, h, label, css, body):
    label = escape(label, quote=True)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
            f"<title>{label}</title><style>text{{{FONT}}}{css}{REDUCED}</style>"
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="{INK}" stroke="{LINE}" stroke-width="2"/>{body}</svg>')


BAR = (".b{transform-box:fill-box;transform-origin:left;animation:b 9s ease-in-out infinite}"
       "@keyframes b{0%{transform:scaleX(0)}14%,94%{transform:none}100%{transform:scaleX(0)}}")


def overview(total, commits, repos, active):
    items = [(total, "contributions / year", AMB), (commits, "commits / year", SKY), (repos, "public repos", COR), (active, "active days / year", AMB)]
    body = text(28, 44, "GitHub at a glance", 24, TXT, 700)
    for i, (n, name, color) in enumerate(items):
        x, y = 28 + (i % 2) * 232, 70 + (i // 2) * 116
        body += text(x, y + 48, f"{n:,}", 48, TXT, 700) + text(x, y + 76, name)
        body += (f'<rect x="{x}" y="{y+90}" width="200" height="4" rx="2" fill="{LINE}"/>'
                 f'<rect class="b" style="animation-delay:{i*.4-7:.1f}s" x="{x}" y="{y+90}" width="200" height="4" rx="2" fill="{color}"/>')
    return svg(500, 310, f"Past year: {total} contributions, {commits} commits, {repos} public repos, {active} active days", BAR, body)


def streak(current, longest, recent):
    body = text(28, 44, "Contribution streak", 24, TXT, 700)
    ring = 2 * 3.14159 * 58
    share = current / longest if longest else 0
    body += (f'<circle cx="110" cy="146" r="58" fill="none" stroke="{LINE}" stroke-width="9"/>'
             f'<circle cx="110" cy="146" r="58" fill="none" stroke="{AMB}" stroke-width="9" stroke-linecap="round" '
             f'stroke-dasharray="{ring*share:.1f} {ring:.1f}" transform="rotate(-90 110 146)" opacity="{1 if share else 0}"/>'
             f'<circle class="o" cx="110" cy="146" r="70" fill="none" stroke="{COR}" stroke-width="3" stroke-linecap="round" stroke-dasharray="40 400"/>')
    body += text(110, 162, current, 46, TXT, 700, 'text-anchor="middle"')
    body += text(214, 128, "days, current streak", 22, MUT) + text(214, 172, longest, 40, SKY, 700)
    body += text(214 + 24 * len(str(longest)) + 8, 172, "days, best this year", 22, MUT)
    top = max(recent) or 1
    for i, c in enumerate(recent):
        color = AMB if c else LINE
        r = 5 + 7 * (c / top) ** .5 if c else 5
        body += f'<circle class="p" style="animation-delay:{i*.15:.2f}s" cx="{38+i*32.5:.1f}" cy="248" r="{r:.1f}" fill="{color}"/>'
    body += text(28, 288, "Last 14 days", 18)
    return svg(500, 310, f"Current streak {current} days, longest streak {longest} days in the past year",
               ".o{transform-origin:110px 146px;animation:o 6s linear infinite}@keyframes o{to{transform:rotate(360deg)}}"
               ".p{transform-box:fill-box;transform-origin:center;animation:p 3s ease-in-out infinite}@keyframes p{0%,30%,100%{transform:none}15%{transform:scale(1.3)}}", body)


def languages(names):
    top = Counter(names).most_common(5)
    body = text(28, 44, "Main language per repo", 24, TXT, 700)
    peak = top[0][1] if top else 1
    for i, (name, n) in enumerate(top):
        y, w = 84 + i * 44, 200 * n / peak
        body += text(28, y + 7, name, 20, TXT, 600) + text(472, y + 7, n, 20, MUT, 600, 'text-anchor="end"')
        body += (f'<rect x="220" y="{y-6}" width="200" height="12" rx="6" fill="{TILE}"/>'
                 f'<rect class="b" style="animation-delay:{i*.3-7:.1f}s" x="220" y="{y-6}" width="{w:.1f}" height="12" rx="6" fill="{[AMB, SKY, COR][i % 3]}"/>')
    return svg(500, 310, "Main language per public repo: " + ", ".join(f"{a} {b}" for a, b in top), BAR, body)


def weekdays(days):
    sums = [0] * 7
    for d, c in days:
        sums[d.weekday()] += c
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    best, peak = sums.index(max(sums)), max(sums) or 1
    body = text(28, 44, "Busiest day of the week", 24, TXT, 700)
    for i, n in enumerate(sums):
        x, h = 32 + i * 64, max(4, 150 * n / peak)
        body += (f'<rect class="v" style="animation-delay:{i*.18:.2f}s" x="{x}" y="{256-h:.1f}" width="48" height="{h:.1f}" rx="8" fill="{AMB if i == best else "#35568A"}"/>'
                 + text(x + 24, 284, names[i], 18, TXT if i == best else MUT, 600, 'text-anchor="middle"')
                 + text(x + 24, f"{248-h:.1f}", n, 17, TXT if i == best else MUT, 600, 'text-anchor="middle"'))
    return svg(500, 310, "Contributions by weekday: " + ", ".join(f"{a} {b}" for a, b in zip(names, sums)),
               ".v{transform-box:fill-box;transform-origin:bottom;animation:v 4s ease-in-out infinite}@keyframes v{0%,40%,100%{transform:none}20%{transform:scaleY(.86)}}", body)


def activity(days, w):
    h, left, right, top, base = 300, 52, w - 28, 76, 246
    peak = max(c for _, c in days) or 1
    step = (right - left) / (len(days) - 1)
    P = [(left + i * step, base - (base - top) * c / peak) for i, (_, c) in enumerate(days)]
    line = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in P)
    body = text(28, 44, f"Activity, last {len(days)} days", 24, TXT, 700)
    for v in sorted({0, peak // 2, peak}):
        y = base - (base - top) * v / peak
        body += f'<path d="M{left},{y:.1f}H{right}" stroke="{LINE}" stroke-width="1"/>' + text(left - 10, f"{y+6:.1f}", v, 17, MUT, 400, 'text-anchor="end"')
    body += (f'<defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="{SKY}" stop-opacity=".45"/><stop offset="1" stop-color="{SKY}" stop-opacity="0"/></linearGradient></defs>'
             f'<path class="a" d="{line}L{right},{base}L{left},{base}z" fill="url(#g)"/>'
             f'<path class="l" pathLength="100" d="{line}" fill="none" stroke="{SKY}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, (x, y) in enumerate(P):
        if days[i][1]:
            body += f'<circle class="d" style="animation-delay:{i*.09-9:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{AMB}"/>'
    fmt = lambda d: f"{d.day} {d:%b}"
    body += text(left, 278, fmt(days[0][0]), 18) + text(right, 278, fmt(days[-1][0]), 18, MUT, 400, 'text-anchor="end"')
    return svg(w, h, f"{sum(c for _, c in days)} contributions in the last {len(days)} days",
               ".l{stroke-dasharray:100;animation:l 12s ease-in-out -9s infinite}@keyframes l{0%{stroke-dashoffset:100}25%,94%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}"
               ".a{animation:a 12s -9s infinite}@keyframes a{0%,15%{opacity:0}30%,92%{opacity:1}100%{opacity:0}}"
               ".d{transform-box:fill-box;transform-origin:center;animation:d 12s infinite}@keyframes d{0%{transform:scale(0)}4%{transform:scale(1.7)}7%,70%{transform:none}76%,100%{transform:scale(0)}}", body)


def city(weeks, w, total):
    """One building per day: weeks run left to right, taller means more contributions."""
    n = len(weeks)
    ux, uy = (w - 110) / n, 56 / n
    vx, vy = -7.5, 9.5
    ox, oy = 84, 176
    peak = max(c for wk in weeks for _, c in wk) or 1
    shades = [("#22375A", "#2C4A78", "#4A74B3"), ("#2F6CA8", "#438CCB", "#6CB8FF"), ("#C07E1F", "#DC9A35", "#FFB84D"), ("#B94A2E", "#DB6243", "#FF7A59")]
    a, b = .8, .8
    span = "a year" if n > 40 else f"{n} weeks"
    body = text(28, 46, "Contribution city", 24, TXT, 700) + text(28, 76, f"{total:,} contributions in {span}. Taller is busier.", 19)
    for i, wk in enumerate(weeks):
        for d, c in wk:
            j = (d.weekday() + 1) % 7
            x, y = ox + i * ux + j * vx, oy + i * uy + j * vy
            A, B = (x, y), (x + a * ux, y + a * uy)
            C, D = (B[0] + b * vx, B[1] + b * vy), (x + b * vx, y + b * vy)
            p = lambda *q: "M" + "L".join(f"{m:.1f},{k:.1f}" for m, k in q) + "z"
            if not c:
                body += f'<path fill="{TILE}" d="{p(A, B, C, D)}"/>'
                continue
            r = (c / peak) ** .5
            t = 10 + 82 * r
            f, s, u = shades[min(3, int(r * 4))]
            up = lambda q: (q[0], q[1] - t)
            body += (f'<g class="c" style="animation-delay:{i*3/n-11:.2f}s"><path fill="{f}" d="{p(D, C, up(C), up(D))}"/>'
                     f'<path fill="{s}" d="{p(C, B, up(B), up(C))}"/><path fill="{u}" d="{p(up(A), up(B), up(C), up(D))}"/></g>')
    return svg(w, 320, f"Isometric city of {total} contributions over the past year" if n > 40 else "Isometric city of recent contributions",
               ".c{transform-box:fill-box;transform-origin:bottom;animation:c 14s cubic-bezier(.3,.7,.2,1) infinite}@keyframes c{0%{transform:scaleY(.08)}8%,90%{transform:none}100%{transform:scaleY(.08)}}", body)


def months(days, w):
    """Last 12 calendar months as bars, busiest one highlighted, with three side facts."""
    sums = Counter()
    for d, c in days:
        sums[(d.year, d.month)] += c
    bars = sorted(sums.items())[-12:]
    peak = max(n for _, n in bars) or 1
    best = max(bars, key=lambda b: b[1])[0]
    top_day, top = max(days, key=lambda d: d[1])
    active = sum(1 for _, c in days if c) or 1
    wide = w > 600
    span, base, h = (640 if wide else w - 56), 268, 320 if wide else 430
    step = span / len(bars)
    body = text(28, 44, "Month by month", 24, TXT, 700)
    for i, ((y, m), n) in enumerate(bars):
        x, bh, hot = 28 + i * step, max(4, 160 * n / peak), (y, m) == best
        name = dt.date(y, m, 1).strftime("%b")
        body += (f'<rect class="v" style="animation-delay:{i*.12-9:.2f}s" x="{x:.1f}" y="{base-bh:.1f}" width="{step*.78:.1f}" height="{bh:.1f}" rx="{8 if wide else 5}" fill="{AMB if hot else "#35568A"}"/>'
                 + text(f"{x+step*.39:.1f}", 296, name if wide else name[0], 18, TXT if hot else MUT, 600, 'text-anchor="middle"'))
        if wide or hot:
            body += text(f"{x+step*.39:.1f}", f"{base-8-bh:.1f}", n, 18, AMB if hot else MUT, 600, 'text-anchor="middle"')
    facts = [(top, f"on {top_day.day} {top_day:%b}, my busiest day", "best day"), (f"{sum(c for _, c in days)/active:.1f}", "per active day", "per active day"),
             (dt.date(*best, 1).strftime("%b"), "is the busiest month", "best month")]
    for i, (n, long, short) in enumerate(facts):
        if wide:
            y = 62 + i * 82
            body += text(708, y + 34, n, 38, TXT, 700) + text(708, y + 60, long, 19)
            if i:
                body += f'<path d="M708,{y-8}H972" stroke="{LINE}" stroke-width="2"/>'
        else:
            body += text(28 + i * 156, 366, n, 36, TXT, 700) + text(28 + i * 156, 396, short, 19)
    return svg(w, h, "Contributions by month: " + ", ".join(f"{dt.date(y, m, 1):%b} {n}" for (y, m), n in bars),
               ".v{transform-box:fill-box;transform-origin:bottom;animation:v 12s cubic-bezier(.3,.7,.2,1) infinite}@keyframes v{0%{transform:scaleY(.03)}9%,94%{transform:none}100%{transform:scaleY(.03)}}", body)


def main(login, out):
    user = fetch(login)
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    weeks = [[(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for d in wk["contributionDays"]] for wk in calendar["weeks"]]
    days = [d for wk in weeks for d in wk]
    counts = [c for _, c in days]
    total = calendar["totalContributions"]
    recent = weeks[-26:]
    langs = [r["primaryLanguage"]["name"] for r in user["repositories"]["nodes"] if r["primaryLanguage"]]
    files = {
        "overview": overview(total, contrib["totalCommitContributions"], user["repositories"]["totalCount"], sum(1 for c in counts if c)),
        "streak": streak(*streaks(counts), counts[-14:]),
        "languages": languages(langs),
        "weekdays": weekdays(days),
        "months": months(days, 1000),
        "months-mobile": months(days, 500),
        "activity": activity(days[-31:], 1000),
        "activity-mobile": activity(days[-14:], 500),
        "city": city(weeks, 1000, total),
        "city-mobile": city(recent, 500, sum(c for wk in recent for _, c in wk)),
    }
    os.makedirs(out, exist_ok=True)
    for name, content in files.items():
        with open(os.path.join(out, f"stats-{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(content)
    print(f"total={total} streaks={streaks(counts)} languages={Counter(langs).most_common(6)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
