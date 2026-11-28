#!/usr/bin/env python3
"""
Regenerates dark_mode.svg / light_mode.svg: a neofetch-style profile card.

The ASCII portrait is derived from avatar.png at build time, and the GitHub
counters and the uptime are read live, so a card committed today does not go
stale on the profile tomorrow. Run it with no arguments.
"""
import html, json, math, sys, urllib.request
from datetime import date

USER     = "code91"
BORN     = date(1991, 5, 14)
ART_W    = 46
ART_ASP  = 1.45          # character cell is taller than wide
RAMP     = " .:-=+*#%@"  # low -> high ink density
MIN_COLW = 42            # right-column width floor, in characters
PAIR_L   = 19            # characters reserved for the left half of a two-up row
SEP      = "  |  "
CHAR_W   = 8.4           # generous advance width: GitHub may fall back from
                         # Consolas to a wider mono, and a narrow guess overflows
X_ART, X_COL, Y0, LH = 24, 404, 40, 15
SECTION_GAP = 12         # blank space above a named section rule

THEMES = {
    "dark":  dict(bg="#0d1117", stroke="#30363d", art="#8b949e", key="#ffa657",
                  dot="#484f58", val="#c9d1d9", rule="#30363d", head="#58a6ff",
                  accent="#3fb950"),
    "light": dict(bg="#ffffff", stroke="#d0d7de", art="#57606a", key="#953800",
                  dot="#afb8c1", val="#1f2328", rule="#d0d7de", head="#0969da",
                  accent="#1a7f37"),
}


def ascii_portrait(path="avatar.png"):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    w, h = im.size
    rows_n = max(1, round(ART_W * (h / w) / ART_ASP))
    px = im.resize((ART_W, rows_n), Image.LANCZOS).load()
    bg = im.getpixel((2, 2))                       # flat background, keyed out
    d = lambda a, b: math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
    rows = []
    for y in range(rows_n):
        line = []
        for x in range(ART_W):
            p = px[x, y]
            if d(p, bg) < 48:
                line.append(" ")
                continue
            lum = (0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]) / 255
            line.append(RAMP[min(len(RAMP) - 1, round((1 - lum) * (len(RAMP) - 1)))])
        rows.append("".join(line).rstrip())
    while rows and not rows[0].strip():  rows.pop(0)
    while rows and not rows[-1].strip(): rows.pop()
    return rows


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER,
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def stats():
    """Live counters. Any failure keeps the number that is already on the card."""
    out = {}
    try:
        u = get(f"https://api.github.com/users/{USER}")
        out["repos"]     = str(u["public_repos"])
        out["followers"] = str(u["followers"])
        out["since"]     = u["created_at"][:4]
    except Exception as e:
        print(f"user stats unavailable: {e}", file=sys.stderr)
    try:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100")
        out["stars"] = str(sum(r.get("stargazers_count", 0) for r in repos))
    except Exception as e:
        print(f"star count unavailable: {e}", file=sys.stderr)
    try:
        out["commits"] = str(get(
            f"https://api.github.com/search/commits?q=author:{USER}&per_page=1"
        )["total_count"])
    except Exception as e:
        print(f"commit count unavailable: {e}", file=sys.stderr)
    return out


def uptime(today=None):
    t = today or date.today()
    y = t.year - BORN.year - ((t.month, t.day) < (BORN.month, BORN.day))
    anniversary = date(t.year if (t.month, t.day) >= (BORN.month, BORN.day)
                       else t.year - 1, BORN.month, BORN.day)
    months = (t.year - anniversary.year) * 12 + t.month - anniversary.month
    if t.day < anniversary.day:
        months -= 1
    m = anniversary.month + months
    ref = date(anniversary.year + (m - 1) // 12, (m - 1) % 12 + 1, anniversary.day)
    days = (t - ref).days
    plural = lambda n, w: f"{n} {w}" + ("" if n == 1 else "s")
    return f"{plural(y,'year')}, {plural(months,'month')}, {plural(days,'day')}"


def fields(s):
    g = lambda k, dflt: s.get(k, dflt)
    return [
        ("@", f"{USER}@github"),
        ("#", None),
        ("OS",                    "macOS, Omarchy, Kali"),
        ("Uptime",                uptime()),
        ("Host",                  "Flat Nine"),
        ("Kernel",                "Founder, AI Infrastructure"),
        ("Shell",                 "herdr"),
        ("Languages.Programming", "Python, Rust, TypeScript, PHP, Perl, SQL"),
        ("Languages.Real",        "Italian, English"),
        ("Instrument",            "Saxophone"),
        ("Hobbies",               "Padel"),
        ("#", "Contact"),
        ("Email",    "mike@flatnine.co"),
        ("LinkedIn", "in/mikerubini"),
        ("Web",      "flatnine.co"),
        ("#", "Running in production"),
        ("PAIR", ("Agents",   "22",  "MCP Tools",  "170")),
        ("PAIR", ("Products", "10+", "Eval Rules", "40")),
        ("#", "GitHub"),
        ("PAIR", ("Repos",   g("repos", "15"),   "Followers", g("followers", "23"))),
        ("PAIR", ("Commits", g("commits", "89"), "Since",     g("since", "2010"))),
    ]


def line_width(kind, val):
    """Character width this row wants, before any padding is applied."""
    if kind == "@":
        return len(val)
    if kind == "#":
        return len(val) + 4 if val else 0
    if kind == "PAIR":
        k2, v2 = val[2], val[3]
        return PAIR_L + len(SEP) + len(k2) + 2 + 1 + len(v2)
    return len(kind) + 2 + 1 + len(val)


def build(theme, art, rows):
    t = THEMES[theme]
    colw = max([MIN_COLW] + [line_width(k, v) for k, v in rows])
    gaps = sum(1 for k, v in rows if k == "#" and v)
    col_h = LH * (len(rows) + 2) + SECTION_GAP * gaps
    height = Y0 + max(LH * len(art), col_h) + 24
    width = X_COL + round(colw * CHAR_W) + 24
    esc = lambda x: html.escape(x, quote=False)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Consolas, Menlo, monospace" font-size="13px">',
        f'<rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="10" '
        f'fill="{t["bg"]}" stroke="{t["stroke"]}"/>',
    ]
    for i, line in enumerate(art):
        svg.append(f'<text x="{X_ART}" y="{Y0 + i*LH}" fill="{t["art"]}" '
                   f'xml:space="preserve">{esc(line)}</text>')

    y = Y0
    for kind, val in rows:
        if kind == "#" and val:
            y += SECTION_GAP
        if kind == "@":
            body = f'<tspan fill="{t["head"]}" font-weight="bold">{esc(val)}</tspan>'
        elif kind == "#":
            if val:
                body = (f'<tspan fill="{t["rule"]}">─ </tspan>'
                        f'<tspan fill="{t["accent"]}">{esc(val)} </tspan>'
                        f'<tspan fill="{t["rule"]}">{"─" * max(2, colw - len(val) - 3)}</tspan>')
            else:
                body = f'<tspan fill="{t["rule"]}">{"─" * colw}</tspan>'
        elif kind == "PAIR":
            k1, v1, k2, v2 = val
            d1 = "." * max(1, PAIR_L - len(k1) - 2 - 1 - len(v1))
            d2 = "." * max(1, colw - PAIR_L - len(SEP) - len(k2) - 2 - 1 - len(v2))
            body = (f'<tspan fill="{t["key"]}">{esc(k1)}: </tspan>'
                    f'<tspan fill="{t["dot"]}">{d1} </tspan>'
                    f'<tspan fill="{t["val"]}">{esc(v1)}</tspan>'
                    f'<tspan fill="{t["dot"]}">{SEP}</tspan>'
                    f'<tspan fill="{t["key"]}">{esc(k2)}: </tspan>'
                    f'<tspan fill="{t["dot"]}">{d2} </tspan>'
                    f'<tspan fill="{t["val"]}">{esc(v2)}</tspan>')
        else:
            pad = "." * max(1, colw - len(kind) - 2 - 1 - len(val))
            body = (f'<tspan fill="{t["key"]}">{esc(kind)}: </tspan>'
                    f'<tspan fill="{t["dot"]}">{pad} </tspan>'
                    f'<tspan fill="{t["val"]}">{esc(val)}</tspan>')
        svg.append(f'<text x="{X_COL}" y="{y}" xml:space="preserve">{body}</text>')
        y += LH

    svg.append("</svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    art  = ascii_portrait()
    rows = fields(stats())
    for theme in THEMES:
        with open(f"{theme}_mode.svg", "w") as fh:
            fh.write(build(theme, art, rows))
        print(f"wrote {theme}_mode.svg")
