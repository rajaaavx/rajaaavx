"""Render dist/profile-scan.svg: ASCII portrait + live GitHub stats in a terminal window.

Needs GITHUB_TOKEN (or GH_TOKEN) in the environment. Standard library only.
"""
import datetime
import json
import os
import pathlib
import random
import urllib.request
from xml.sax.saxutils import escape

USER = "rajaaavx"
HERE = pathlib.Path(__file__).parent
STATIC = [  # facts the API can't give us
    ("Subject", "Andreas Tri Dewa Putra"),
    ("Handle", f"@{USER}"),
    ("Role", "Network Technology student @ BINUS"),
    ("Focus", "Cloud · Cybersecurity"),
    # stack grouped as a tree so 16 tools fit in four short rows
    ("Stack", "Azure · Terraform · Docker · Kubernetes", "├ cloud "),
    ("", "Wazuh · Grafana · Wireshark · Nmap", "├ secops"),
    ("", "Go · Python · Bash · Git", "├ code  "),
    ("", "Linux · Kali · Cisco Packet Tracer", "└ infra "),
    ("Status", "Open to cloud / security internship"),
]
CONTACT = "andreastri-portofolio.vercel.app"

QUERY = """query($login: String!) { user(login: $login) {
  repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
    totalCount }
  latest: repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 3, orderBy: {field: PUSHED_AT, direction: DESC}) {
    nodes { name pushedAt } }
  contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date contributionCount } } } } } }"""


def fetch_stats():
    token = os.environ.get("GITHUB_TOKEN") or os.environ["GH_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-scan"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(f"GitHub API error: {body['errors']}")
    u = body["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    daily = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    days = [c for _, c in daily]
    return {
        "daily": daily,
        "repos": u["repositories"]["totalCount"],
        # most recently pushed public repo, skipping this profile repo (the hourly bot push would always win)
        "latest": next((r for r in u["latest"]["nodes"] if r["name"] != USER), None),
        "contributions": cal["totalContributions"],
        "active": sum(1 for d in days if d > 0),
    }


def shade(glyphs, levels):
    """One line of glyphs as tspans grouped by brightness level (0-7), so tones read smoothly."""
    out, i = [], 0
    while i < len(glyphs):
        j, lv = i, levels[i] if i < len(levels) else " "
        while j < len(glyphs) and (levels[j] if j < len(levels) else " ") == lv:
            j += 1
        run = escape(glyphs[i:j])
        out.append(run if lv == " " else f'<tspan class="a{lv}">{run}</tspan>')
        i = j
    return "".join(out)


SCAN_S = 9  # one slow sweep (~6.7s) then a short pause
LIVE_KEYS = {"Repositories", "Contributions", "Active days"}


def render(stats, portrait_lines, portrait_levels, today):
    W, H = 900, 470
    rows = STATIC + [
        ("Repositories", f"{stats['repos']}"),
        ("Contributions", f"{stats['contributions']:,} in the last year"),
        ("Active days", f"{stats['active']}"),
        ("Contact", CONTACT),
    ]
    # left panel: portrait
    px, py, pw, ph = 24, 56, 330, 382
    cols = max(len(l) for l in portrait_lines)
    fs = min((pw - 16) / (cols * 0.6), (ph - 40) / len(portrait_lines))  # glyph width = 0.6 * fs
    ax = px + (pw - cols * fs * 0.6) / 2
    ay = py + 30
    art = "\n".join(
        f'<text x="{ax:.1f}" y="{ay + i * fs:.1f}">{shade(l, portrait_levels[i])}</text>'
        for i, l in enumerate(portrait_lines) if l.strip()
    )
    # glitch "blitz": short bright bursts at a few random cells, reseeded daily
    rnd = random.Random(today)
    cells = [(i, j) for i, l in enumerate(portrait_lines) for j, c in enumerate(l[:-4]) if c not in " .'`^,:;"]
    bursts = []
    for i, j in rnd.sample(cells, min(14, len(cells))):
        n = rnd.randint(2, 5)
        gx, gy = ax + j * fs * 0.6, ay + i * fs
        bursts.append(
            f'<g class="gl" style="animation-delay:{rnd.uniform(0, 7):.2f}s;animation-duration:{rnd.uniform(3, 7):.2f}s">'
            f'<rect x="{gx:.1f}" y="{gy - fs * 0.85:.1f}" width="{n * fs * 0.6:.1f}" height="{fs:.1f}" fill="#0f1720"/>'
            f'<text x="{gx:.1f}" y="{gy:.1f}">{escape("".join(rnd.choice("#%@$&8B/\\|<>") for _ in range(n)))}</text></g>'
        )
    glitch = "".join(bursts)
    # right panel: whoami
    rx, rw = 374, 502
    row_h = (ph - 56) / len(rows)
    info = []
    for i, (k, v, *tag) in enumerate(rows):
        y = py + 50 + i * row_h
        tag = f'<tspan class="tag">{escape(tag[0])}  </tspan>' if tag else ""
        info.append(
            f'<g class="row" style="animation-delay:{0.3 + i * 0.12:.2f}s">'
            f'<text class="k" x="{rx + 20}" y="{y:.1f}">{escape(k)}</text>'
            f'<text class="v{" sm" if tag else ""}{" amb" if k in LIVE_KEYS else ""}" x="{rx + 140}" y="{y:.1f}">{tag}{escape(v)}</text>'
            + (f'<line x1="{rx + 20}" x2="{rx + rw - 20}" y1="{y + 9:.1f}" y2="{y + 9:.1f}" class="sep"/>'
               if not tag or "└" in tag else "")  # one separator under the whole stack group
            + "</g>"
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Profile scan of {USER}">
<title>Profile scan of {USER}</title>
<defs>
  <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#5eead4" stop-opacity="0"/>
    <stop offset="0.85" stop-color="#5eead4" stop-opacity="0.35"/>
    <stop offset="1" stop-color="#ccfbf1" stop-opacity="0.9"/>
  </linearGradient>
  <clipPath id="pclip"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10"/></clipPath>
  <!-- thin band that rides on the beam line; the art inside it is drawn again through a warp filter -->
  <clipPath id="band"><rect x="{px}" y="{py - 26}" width="{pw}" height="34">
    <animate attributeName="y" values="{py - 26};{py + ph + 34};{py + ph + 34}" keyTimes="0;0.75;1" dur="{SCAN_S}s" repeatCount="indefinite"/>
  </rect></clipPath>
  <filter id="warp" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.004 0.45" numOctaves="1" seed="3" result="n">
      <animate attributeName="seed" values="3;9;17;5;12" dur="0.5s" calcMode="discrete" repeatCount="indefinite"/>
    </feTurbulence>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="18" xChannelSelector="R" yChannelSelector="A"/>
    <feColorMatrix type="matrix" values="1.3 0 0 0 .05  0 1.3 0 0 .05  0 0 1.3 0 .05  0 0 0 1 0"/>
  </filter>
</defs>
<style>
  text {{ font-family: 'JetBrains Mono','Fira Code',Consolas,'Courier New',monospace; }}
  .art text {{ font-size: {fs:.2f}px; fill: #5eead4; white-space: pre; }}
  .a0 {{ fill-opacity: .18; }} .a1 {{ fill-opacity: .28; }} .a2 {{ fill-opacity: .4; }} .a3 {{ fill-opacity: .52; }}
  .a4 {{ fill-opacity: .66; }} .a5 {{ fill-opacity: .8; }} .a6 {{ fill: #7cf0dc; }} .a7 {{ fill: #c4fbf0; }}
  .lbl {{ font-size: 11px; fill: #5eead4; letter-spacing: 1.5px; font-weight: 700; }}
  .title {{ font-size: 12px; fill: #7f9c98; }}
  .k {{ font-size: 13px; fill: #7f9c98; }}
  .v {{ font-size: 13px; fill: #e6edf3; font-weight: 600; }}
  .sm {{ font-size: 12px; }}
  .tag {{ fill: #4f8f84; font-weight: 400; white-space: pre; }}
  .sep {{ stroke: #16262b; stroke-dasharray: 2 3; }}
  .foot {{ font-size: 10px; fill: #4f8f84; }}
  .amb {{ fill: #ccfbf1; }}
  .row {{ animation: in .4s ease-out backwards; }} /* visible even where animations don't run */
  .live {{ animation: blink 1.2s steps(2, start) infinite; }}
  .gl {{ opacity: 0; animation: zap 5s steps(1) infinite; }}
  .gl text {{ fill: #ccfbf1; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateX(-6px); }} to {{ opacity: 1; transform: none; }} }}
  @keyframes blink {{ to {{ visibility: hidden; }} }}
  @keyframes zap {{ 0%,90% {{ opacity: 0; }} 91% {{ opacity: 1; }} 93% {{ opacity: .3; }} 94% {{ opacity: 1; }} 96%,100% {{ opacity: 0; }} }}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="#0b1117" stroke="#1f3a40"/>
<circle cx="26" cy="24" r="6" fill="#ff5f57"/><circle cx="46" cy="24" r="6" fill="#febc2e"/><circle cx="66" cy="24" r="6" fill="#28c840"/>
<text class="title" x="{W / 2}" y="28" text-anchor="middle">{USER}@github:~$ ./profile-scan --live</text>

<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="#0f1720" stroke="#1f3a40"/>
<text class="lbl" x="{px + 14}" y="{py + 20}">PORTRAIT.SCAN</text>
<g clip-path="url(#pclip)">
  <g id="artg" class="art">{art}{glitch}</g>
  <g clip-path="url(#band)">
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#0f1720"/>
    <use href="#artg" filter="url(#warp)"/>
  </g>
  <rect x="{px}" y="{py - 60}" width="{pw}" height="60" fill="url(#beam)">
    <animate attributeName="y" values="{py - 60};{py + ph};{py + ph}" keyTimes="0;0.75;1" dur="{SCAN_S}s" repeatCount="indefinite"/>
  </rect>
</g>

<rect x="{rx}" y="{py}" width="{rw}" height="{ph}" rx="10" fill="#0f1720" stroke="#1f3a40"/>
<text class="lbl" x="{rx + 20}" y="{py + 20}">WHOAMI.LOG</text>
<g class="live"><circle cx="{rx + rw - 56}" cy="{py + 16}" r="4" fill="#ff5f57"/><text class="lbl" x="{rx + rw - 46}" y="{py + 20}" fill="#ff7b72">LIVE</text></g>
{"".join(info)}

<text class="foot" x="{W - 24}" y="{H - 14}" text-anchor="end">updated {today} · data from the GitHub API</text>
</svg>
"""


STYLE = """<style>
  text { font-family: 'JetBrains Mono','Fira Code',Consolas,'Courier New',monospace; }
  .lbl { font-size: 11px; fill: #5eead4; letter-spacing: 1.5px; font-weight: 700; }
  .muted { fill: #7f9c98; } .dim { fill: #4f8f84; } .bright { fill: #e6edf3; } .accent { fill: #ccfbf1; }
</style>"""


def panel(w, h, label, right=""):
    return (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="#0f1720" stroke="#1f3a40"/>'
            f'<text class="lbl" x="22" y="28">{label}</text>'
            + (f'<text class="dim" x="{w - 22}" y="28" font-size="11" text-anchor="end">{escape(right)}</text>' if right else ""))


def render_about(latest):
    W, H = 900, 196
    now = "–"
    if latest:
        now = f'last push to {latest["name"]} · {datetime.date.fromisoformat(latest["pushedAt"][:10]).strftime("%d %b")}'

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="About">
<title>About</title>{STYLE}{panel(W, H, "ABOUT.TXT")}
<text class="bright" x="22" y="66" font-size="20" font-weight="700">Cloud and security, from the network up.</text>
<text class="muted" x="22" y="96" font-size="13">Network Technology student at BINUS. I deploy on Azure with Terraform and Kubernetes,</text>
<text class="muted" x="22" y="116" font-size="13">and watch what runs there with Wazuh and Grafana.</text>
<line x1="22" x2="{W - 22}" y1="136" y2="136" stroke="#16262b" stroke-dasharray="2 3"/>
<text class="muted" x="22" y="160" font-size="13">now</text><text x="90" y="160" font-size="13" fill="#5eead4">{escape(now)}</text>
<text class="muted" x="22" y="182" font-size="13">goal</text><text class="accent" x="90" y="182" font-size="13" font-weight="700">cloud or cybersecurity internship</text>
</svg>
"""


def smooth_path(pts):
    """Monotone cubic through the points (Fritsch-Carlson), so the curve never dips below zero."""
    n = len(pts)
    d = [(pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]) for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0
    out = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        h = (x1 - x0) / 3
        out.append(f"C{x0 + h:.1f},{y0 + m[i] * h:.1f} {x1 - h:.1f},{y1 - m[i + 1] * h:.1f} {x1:.1f},{y1:.1f}")
    return "".join(out)


def render_activity(daily, days=14):
    W, H = 900, 270
    data = daily[-days:]
    counts = [c for _, c in data]
    top = max(4, max(counts))
    step = max(1, -(-top // 4))  # ceil(top / 4) so there are about four grid lines
    top = step * 4
    x0, x1, y0, y1 = 64, W - 30, 54, H - 50
    xs = [x0 + i * (x1 - x0) / (len(data) - 1) for i in range(len(data))]
    pts = [(x, y1 - c / top * (y1 - y0)) for x, c in zip(xs, counts)]
    grid = "".join(
        f'<line x1="{x0}" x2="{x1}" y1="{y1 - k * step / top * (y1 - y0):.1f}" y2="{y1 - k * step / top * (y1 - y0):.1f}" stroke="#16262b" stroke-dasharray="2 4"/>'
        f'<text class="dim" x="{x0 - 12}" y="{y1 - k * step / top * (y1 - y0) + 4:.1f}" font-size="11" text-anchor="end">{k * step}</text>'
        for k in range(5))
    xlab = "".join(
        f'<text class="dim" x="{xs[i]:.1f}" y="{y1 + 22}" font-size="11" text-anchor="middle">'
        f'{datetime.date.fromisoformat(data[i][0]).strftime("%d %b")}</text>'
        for i in range(0, len(data), 2))
    line = smooth_path(pts)
    area = f"{line}L{x1},{y1}L{x0},{y1}Z"
    peak = max(range(len(counts)), key=lambda i: counts[i])
    # dots pop in left to right, in step with the line being drawn
    dots = "".join(f'<circle class="dot" style="animation-delay:{0.1 + 2.0 * i / (len(pts) - 1):.2f}s" cx="{x:.1f}" cy="{y:.1f}" '
                   f'r="{4.5 if c else 3}" fill="{"#5eead4" if c else "#1f3a40"}"/>'
                   for i, ((x, y), c) in enumerate(zip(pts, counts)))
    px, py = pts[peak]
    total = sum(counts)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} contributions in the last {days} days">
<title>{total} contributions in the last {days} days</title>{STYLE}
<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#2dd4bf" stop-opacity=".3"/><stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/></linearGradient>
  <filter id="glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="4"/></filter></defs>
<style>
  .ln {{ animation: draw 2.2s ease-out backwards; }}
  .area {{ animation: fade 1.4s ease-out 1s backwards; }}
  .dot {{ transform-box: fill-box; transform-origin: center; animation: pop .45s ease-out backwards; }}
  .peak {{ animation: fade .5s ease-out 2.2s backwards; }}
  .ring {{ opacity: 0; transform-box: fill-box; transform-origin: center; animation: ring 2s ease-out 2.4s infinite; }}
  @keyframes draw {{ from {{ stroke-dashoffset: 1; }} }}
  @keyframes fade {{ from {{ opacity: 0; }} }}
  @keyframes pop {{ 0% {{ transform: scale(0); }} 70% {{ transform: scale(1.5); }} 100% {{ transform: scale(1); }} }}
  @keyframes ring {{ 0% {{ transform: scale(1); opacity: .8; }} 100% {{ transform: scale(3.2); opacity: 0; }} }}
</style>
{panel(W, H, "ACTIVITY.LOG", f"{total} contributions · last {days} days")}
{grid}{xlab}
<path class="area" d="{area}" fill="url(#fill)"/>
<path id="trace" class="ln" d="{line}" pathLength="1" stroke-dasharray="1" fill="none" stroke="#5eead4" stroke-width="3" stroke-linejoin="round"/>
{dots}
<g opacity="0">
  <circle r="9" fill="#5eead4" filter="url(#glow)"/><circle r="3.5" fill="#ccfbf1"/>
  <animateMotion dur="7s" begin="2.6s" repeatCount="indefinite" calcMode="linear"><mpath href="#trace"/></animateMotion>
  <set attributeName="opacity" to="1" begin="2.6s"/>
</g>
<circle class="ring" cx="{px:.1f}" cy="{py:.1f}" r="5" fill="none" stroke="#5eead4" stroke-width="1.5"/>
<g class="peak"><circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="#ccfbf1" stroke="#0b1117" stroke-width="2"/>
<text class="accent" x="{px:.1f}" y="{py - 12:.1f}" font-size="12" font-weight="700" text-anchor="middle">{counts[peak]}</text></g>
</svg>
"""


def main():
    lines = (HERE / "portrait.txt").read_text(encoding="utf-8").splitlines()
    levels = (HERE / "portrait.lvl").read_text(encoding="utf-8").splitlines()
    levels += [""] * (len(lines) - len(levels))
    stats = fetch_stats()
    files = {
        "profile-scan.svg": render(stats, lines, levels, datetime.date.today().isoformat()),
        "about.svg": render_about(stats["latest"]),
        "activity.svg": render_activity(stats["daily"]),
    }
    out = pathlib.Path(os.environ.get("OUT_DIR", "dist"))
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in files.items():
        # keep the files ASCII so no viewer mis-decodes them
        (out / name).write_text(svg.encode("ascii", "xmlcharrefreplace").decode(), encoding="utf-8")
        print("wrote", out / name)


if __name__ == "__main__":
    main()
