"""Render dist/profile-scan.svg: ASCII portrait + live GitHub stats in a terminal window.

Needs GITHUB_TOKEN (or GH_TOKEN) in the environment. Standard library only.
"""
import datetime
import json
import os
import pathlib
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
  contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { contributionCount } } } } } }"""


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
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    return {
        "repos": u["repositories"]["totalCount"],
        "contributions": cal["totalContributions"],
        "active": sum(1 for d in days if d > 0),
    }


def render(stats, portrait_lines, today):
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
        f'<text x="{ax:.1f}" y="{ay + i * fs:.1f}">{escape(l)}</text>'
        for i, l in enumerate(portrait_lines) if l.strip()
    )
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
            f'<text class="v{" sm" if tag else ""}" x="{rx + 140}" y="{y:.1f}">{tag}{escape(v)}</text>'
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
  <filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="3"/></filter>
</defs>
<style>
  text {{ font-family: 'JetBrains Mono','Fira Code',Consolas,'Courier New',monospace; }}
  .art text {{ font-size: {fs}px; fill: #5eead4; white-space: pre; }}
  .lbl {{ font-size: 11px; fill: #5eead4; letter-spacing: 1.5px; font-weight: 700; }}
  .title {{ font-size: 12px; fill: #8b949e; }}
  .k {{ font-size: 13px; fill: #7fbfb3; }}
  .v {{ font-size: 13px; fill: #e6edf3; font-weight: 600; }}
  .sm {{ font-size: 12px; }}
  .tag {{ fill: #4f8f84; font-weight: 400; white-space: pre; }}
  .sep {{ stroke: #1f3d39; stroke-dasharray: 2 3; }}
  .foot {{ font-size: 10px; fill: #4b6b66; }}
  .row {{ animation: in .4s ease-out backwards; }} /* visible even where animations don't run */
  .live {{ animation: blink 1.2s steps(2, start) infinite; }}
  .art {{ animation: flicker 4s linear infinite; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateX(-6px); }} to {{ opacity: 1; transform: none; }} }}
  @keyframes blink {{ to {{ visibility: hidden; }} }}
  @keyframes flicker {{ 0%,100% {{ opacity: .95; }} 48% {{ opacity: .95; }} 50% {{ opacity: .7; }} 52% {{ opacity: .95; }} }}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="#0b1416" stroke="#2dd4bf" stroke-opacity=".55"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="#2dd4bf" stroke-opacity=".25" filter="url(#glow)"/>
<circle cx="26" cy="24" r="6" fill="#ff5f57"/><circle cx="46" cy="24" r="6" fill="#febc2e"/><circle cx="66" cy="24" r="6" fill="#28c840"/>
<text class="title" x="{W / 2}" y="28" text-anchor="middle">{USER}@github:~$ ./profile-scan --live</text>

<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="#0d1b1d" stroke="#2dd4bf" stroke-opacity=".5"/>
<text class="lbl" x="{px + 14}" y="{py + 20}">PORTRAIT.SCAN</text>
<g clip-path="url(#pclip)">
  <g class="art">{art}</g>
  <rect x="{px}" y="{py - 60}" width="{pw}" height="60" fill="url(#beam)">
    <animate attributeName="y" values="{py - 60};{py + ph};{py + ph}" keyTimes="0;0.8;1" dur="3.5s" repeatCount="indefinite"/>
  </rect>
</g>

<rect x="{rx}" y="{py}" width="{rw}" height="{ph}" rx="10" fill="#0d1b1d" stroke="#2dd4bf" stroke-opacity=".5"/>
<text class="lbl" x="{rx + 20}" y="{py + 20}">WHOAMI.LOG</text>
<g class="live"><circle cx="{rx + rw - 56}" cy="{py + 16}" r="4" fill="#ff5f57"/><text class="lbl" x="{rx + rw - 46}" y="{py + 20}" fill="#ff7b72">LIVE</text></g>
{"".join(info)}

<text class="foot" x="{W - 24}" y="{H - 14}" text-anchor="end">updated {today} · data from the GitHub API</text>
</svg>
"""


def main():
    lines = (HERE / "portrait.txt").read_text(encoding="utf-8").splitlines()
    svg = render(fetch_stats(), lines, datetime.date.today().isoformat())
    svg = svg.encode("ascii", "xmlcharrefreplace").decode()  # keep the file ASCII so no viewer mis-decodes it
    out = pathlib.Path(os.environ.get("OUT_DIR", "dist"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "profile-scan.svg").write_text(svg, encoding="utf-8")
    print("wrote", out / "profile-scan.svg")


if __name__ == "__main__":
    main()
