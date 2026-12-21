"""Draws dist/snake.svg and dist/stats.svg from your GitHub contributions."""
import json, os, urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "yukishizuku-io")
BG, PANEL, TEXT, MUTED, RED = "#0d1117", "#161b22", "#e6e6e6", "#8b8b8b", "#a8323e"
SHADES = ["#161b22", "#3a3a3a", "#5e5e5e", "#8f8f8f", "#cfcfcf"]
FONT = "font-family='ui-monospace,Menlo,Consolas,monospace'"

def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
    weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    names = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    return [[(d["date"], d["contributionCount"], names.index(d["contributionLevel"]))
             for d in w["contributionDays"]] for w in weeks]

def streaks(days):
    run = best = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    cur = 0
    # today having no commit yet does not break the streak
    tail = days[:-1] if days and not days[-1][1] else days
    for _, n, _ in reversed(tail):
        if not n: break
        cur += 1
    return cur, best

def snake(weeks, streak):
    S, G, X, Y = 12, 15, 24, 24
    W, H = len(weeks) * G + 2 * X, 7 * G + 2 * Y
    cells = {}
    for c, w in enumerate(weeks):
        for d in w:
            row = (date.fromisoformat(d[0]).weekday() + 1) % 7
            cells[(c, row)] = d[2]
    # visit every active box, column by column, zig-zag
    targets = []
    for c in range(len(weeks)):
        col = sorted(r for (cc, r), l in cells.items() if cc == c and l)
        targets += [(c, r) for r in (col[::-1] if c % 2 else col)]
    path, pos = [(-1, 3)], [-1, 3]
    for tc, tr in targets + [(len(weeks) + 10, 3)]:
        while pos != [tc, tr]:
            if pos[0] != tc: pos[0] += 1 if tc > pos[0] else -1
            else: pos[1] += 1 if tr > pos[1] else -1
            path.append(tuple(pos))
    length = max(5, min(streak + 3, 20))          # longer streak = longer snake
    n = len(path) - 1
    dur = max(8, round(n * 0.11 / 0.8, 1))
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>",
           f"<rect width='{W}' height='{H}' rx='8' fill='{BG}'/>"]
    first = {}
    for i, p in enumerate(path):
        first.setdefault(p, i)
    for (c, r), lvl in cells.items():
        x, y = X + c * G, Y + r * G
        out.append(f"<rect x='{x}' y='{y}' width='{S}' height='{S}' rx='2' fill='{SHADES[0]}'/>")
        if not lvl: continue
        t = first[(c, r)] / n * 0.8
        kt = f"0;{t:.4f};{t + 0.04:.4f};0.86;0.95;1"
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):   # four shards
            mx, my = (dx * 2 - 1) * 7, (dy * 2 - 1) * 7
            out.append(
                f"<rect x='{x + dx * 6}' y='{y + dy * 6}' width='6' height='6' fill='{SHADES[lvl]}'>"
                f"<animateTransform attributeName='transform' type='translate' dur='{dur}s' repeatCount='indefinite' "
                f"keyTimes='{kt}' values='0 0;0 0;{mx} {my};{mx} {my};0 0;0 0'/>"
                f"<animate attributeName='opacity' dur='{dur}s' repeatCount='indefinite' keyTimes='{kt}' values='1;1;0;0;1;1'/></rect>")
    times = ";".join(f"{i / n * 0.8:.4f}" for i in range(n + 1)) + ";1"
    for s in range(length - 1, -1, -1):
        pts = [path[i - s] if i >= s else (-3, 3) for i in range(n + 1)]
        pts.append(pts[-1])
        size = S if s == 0 else max(6, S - s * 0.4)
        off = (S - size) / 2
        xs = ";".join(f"{X + c * G + off:g}" for c, _ in pts)
        ys = ";".join(f"{Y + r * G + off:g}" for _, r in pts)
        fill = "#f2f2f2" if s == 0 else f"hsl(0,0%,{max(35, 80 - s * 3)}%)"
        anim = lambda a, v: f"<animate attributeName='{a}' dur='{dur}s' repeatCount='indefinite' keyTimes='{times}' values='{v}'/>"
        out.append(f"<rect x='-60' y='-60' width='{size:g}' height='{size:g}' rx='3' fill='{fill}'>{anim('x', xs)}{anim('y', ys)}</rect>")
        if s == 0:   # tiny red eye
            ex = ";".join(f"{X + c * G + 8:g}" for c, _ in pts)
            ey = ";".join(f"{Y + r * G + 4:g}" for _, r in pts)
            out.append(f"<circle cx='-60' cy='-60' r='1.8' fill='{RED}'>{anim('cx', ex)}{anim('cy', ey)}</circle>")
    return "".join(out) + "</svg>"

def stats(days, cur, best):
    total = sum(d[1] for d in days)
    last = days[-30:]
    top = max(1, max(d[1] for d in last))
    t = lambda x, y, s, size, fill=TEXT: f"<text x='{x}' y='{y}' text-anchor='middle' font-size='{size}' fill='{fill}' {FONT}>{s}</text>"
    pts = " ".join(f"{40 + i * 740 / max(1, len(last) - 1):.1f},{255 - d[1] / top * 80:.1f}" for i, d in enumerate(last))
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 820 280' width='820' height='280'>"
        f"<rect width='820' height='280' rx='8' fill='{BG}'/><rect x='10' y='10' width='800' height='130' rx='6' fill='{PANEL}'/>"
        + t(143, 74, total, 36) + t(143, 108, "contributions this year", 13, MUTED)
        + f"<circle cx='410' cy='62' r='38' fill='none' stroke='{RED}' stroke-width='3'/>"
        + t(410, 74, cur, 32) + t(410, 126, "current streak", 13, MUTED)
        + t(677, 74, best, 36) + t(677, 108, "longest streak", 13, MUTED)
        + f"<line x1='40' y1='255' x2='780' y2='255' stroke='#333'/>"
        + f"<polyline points='{pts}' fill='none' stroke='#cfcfcf' stroke-width='2'/>"
        + t(410, 165, "last 30 days", 13, MUTED) + "</svg>")

def build(weeks):
    days = [d for w in weeks for d in w]
    cur, best = streaks(days)
    os.makedirs("dist", exist_ok=True)
    open("dist/snake.svg", "w").write(snake(weeks, cur))
    open("dist/stats.svg", "w").write(stats(days, cur, best))
    print("streak", cur, "best", best, "total", sum(d[1] for d in days))

if __name__ == "__main__":
    build(fetch())
