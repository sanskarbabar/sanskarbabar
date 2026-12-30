"""Draws the profile artwork into assets/. Needs: pip install fonttools, plus the
Bangers font. Lettering is saved as outlines because GitHub blocks web fonts in images.

    python tools/build_art.py
"""
import math, os, random
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = Path(__file__).resolve().parent.parent / "assets"
USER_FONTS = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts"
INK, RED, DEEP, BLUE, NIGHT, YEL, WHITE = (
    "#0d0b1e", "#e3202f", "#a10f22", "#2456d6", "#142a78", "#ffd02e", "#ffffff")


def find_font(name):
    for d in (USER_FONTS, Path("C:/Windows/Fonts")):
        if (d / name).exists():
            return d / name
    raise SystemExit(f"Font not found: {name}")


class Face:
    def __init__(self, path, **kw):
        self.f = TTFont(path, **kw)
        self.gs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def width(self, s, size, track=0):
        return sum(self.gs[self.cmap[ord(c)]].width * size / self.upm + track for c in s)

    def path(self, s, x, y, size, anchor="start", track=0):
        k = size / self.upm
        w = self.width(s, size, track)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        for c in s:
            g = self.gs[self.cmap[ord(c)]]
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += g.width * k + track
        return pen.getCommands()


BANG = Face(find_font("Bangers-Regular.ttf"))
DEVA = Face(find_font("Nirmala.ttc"), fontNumber=0)


def text(s, x, y, size, fill=INK, anchor="start", track=1, face=BANG):
    return f'<path fill="{fill}" d="{face.path(s, x, y, size, anchor, track)}"/>'


def title(s, x, y, size, fill=WHITE, side=RED, depth=8, anchor="start"):
    """Comic logo lettering: ink outline, solid extrusion, bright face."""
    d = BANG.path(s, x, y, size, anchor, size * .03)
    o = size * .13
    ex = "".join(f'<use href="#{uid(s)}" x="{i}" y="{i}"/>' for i in range(0, depth + 1, 2))
    return (f'<defs><path id="{uid(s)}" d="{d}"/></defs>'
            f'<g fill="{INK}" stroke="{INK}" stroke-width="{o:.1f}" stroke-linejoin="round">{ex}</g>'
            f'<g fill="{side}">{ex}</g><use href="#{uid(s)}" fill="{fill}"/>')


def uid(s):
    return "t" + "".join(c for c in s if c.isalnum())


def caption(lines, x, y, size=30, fill=WHITE, color=INK, pad=16):
    w = max(BANG.width(l, size, 1) for l in lines) + pad * 2
    lh = size * 1.18
    h = lh * len(lines) + pad * 1.3
    out = (f'<rect x="{x+6}" y="{y+6}" width="{w:.0f}" height="{h:.0f}" fill="{INK}"/>'
           f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h:.0f}" fill="{fill}" stroke="{INK}" stroke-width="5"/>')
    for i, l in enumerate(lines):
        out += text(l, x + pad, y + pad * .65 + size * .92 + i * lh, size, color)
    return out


def web(cx, cy, radii, spokes, a0=0.0, a1=360.0, sag=.80, color=INK, w=3, op=1):
    full = abs(a1 - a0) >= 360
    n = spokes if full else spokes - 1
    ang = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + (0 if full else 1))]
    p = lambda a, r: (cx + r * math.cos(a), cy + r * math.sin(a))
    d = "".join("M%.0f %.0fL%.0f %.0f" % (cx, cy, *p(a, radii[-1] * 1.12)) for a in ang)
    pairs = list(zip(ang, ang[1:] + ([ang[0] + 2 * math.pi] if full else [])))
    for r in radii:
        for a, b in pairs:
            d += "M%.0f %.0fQ%.0f %.0f %.0f %.0f" % (*p(a, r), *p((a + b) / 2, r * sag), *p(b, r))
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>'


HEAD = "M0-78C44-78 66-46 64-6C62 36 32 72 0 84C-32 72-62 36-64-6C-66-46-44-78 0-78Z"


def mask(tf="", blink=False):
    eye = "M10 12C14-14 34-32 56-34C60-8 46 18 12 20Z"
    e = "".join(f'<g transform="scale({s} 1)"><path d="{eye}" fill="{WHITE}" stroke="{INK}" '
                f'stroke-width="9" stroke-linejoin="round"/></g>' for s in (1, -1))
    cls = ' class="eyes"' if blink else ""
    return (f'<g transform="{tf}"><path d="{HEAD}" fill="{RED}"/>'
            f'<g clip-path="url(#head)">{web(0, 14, [20, 40, 62, 86], 14, 90, 450, .84, INK, 2.6)}'
            f'<path d="M64-60C70 20 40 70 0 90C60 80 90 20 64-60Z" fill="{INK}" opacity=".25"/></g>'
            f'<path d="{HEAD}" fill="none" stroke="{INK}" stroke-width="8"/><g{cls}>{e}</g></g>')


def limb(d, w, color):
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w+12}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')


def hero():
    """Hangs upside down from a thread at x=0; feet near y=0, head near y=320."""
    s = f'<path d="M0-900V120" stroke="{INK}" stroke-width="10"/><path d="M0-900V120" stroke="{WHITE}" stroke-width="5"/>'
    for m in (1, -1):
        s += f'<g transform="scale({m} 1)">'
        s += limb("M20 146L98 74", 34, BLUE) + limb("M98 74L62 44", 28, BLUE) + limb("M62 44L12 8", 25, RED)
        s += f'<path d="M98 74L70 50" stroke="{BLUE}" stroke-width="28" stroke-linecap="round"/></g>'
    s += (f'<path d="M-32 132C-26 170-44 190-58 226C-40 254 40 254 58 226C44 190 26 170 32 132Z" fill="{BLUE}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
          f'<path d="M-24 136C-16 172-24 194-54 226C-38 250 38 250 54 226C24 194 16 172 24 136Z" fill="{RED}"/>'
          f'<path d="M-26 150H26M-22 168H22M-30 188H30M-44 208H44M0 136V240" stroke="{INK}" stroke-width="2.4"/>')
    # chest emblem: a small original spider
    s += (f'<g transform="translate(0 204)" fill="{INK}" stroke="{INK}" stroke-width="3" stroke-linecap="round"><ellipse rx="6" ry="10"/>'
          f'<path fill="none" d="M4-4L16-12L18-24M5 0L20-3L26-12M5 3L18 8L22 18M3 7L11 16L10 25M-4-4L-16-12L-18-24M-5 0L-20-3L-26-12M-5 3L-18 8L-22 18M-3 7L-11 16L-10 25"/></g>')
    # one hand on the thread, the other flicking a web
    s += limb("M52 226L104 186", 27, RED) + limb("M104 186L8 104", 24, RED)
    s += limb("M-52 226L-112 252", 27, RED) + limb("M-112 252L-172 206", 24, RED)
    s += limb("M-172 206L-196 200M-172 206L-184 182", 8, RED)
    return s + mask("translate(0 304) rotate(180) scale(1.08)", True)


DEFS = (f'<clipPath id="head"><path d="{HEAD}"/></clipPath>'
        '<pattern id="dot" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="8" cy="8" r="4.4" fill="#0d0b1e"/></pattern>'
        '<pattern id="dotw" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="8" cy="8" r="3.4" fill="#fff"/></pattern>')


def page(name, w, h, label, body, css=""):
    m = 14
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
           f'<title>{label}</title><style>{css}</style><defs>{DEFS}<clipPath id="fr"><rect x="{m}" y="{m}" width="{w-2*m}" height="{h-2*m}"/></clipPath></defs>'
           f'<rect width="{w}" height="{h}" fill="{WHITE}"/><g clip-path="url(#fr)">{body}</g>'
           f'<rect x="{m}" y="{m}" width="{w-2*m}" height="{h-2*m}" fill="none" stroke="{INK}" stroke-width="8"/></svg>')
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"{name}: {len(svg)//1024} KB")


def bg(w, h, c, dots="dot", op=.13):
    return f'<rect width="{w}" height="{h}" fill="{c}"/><rect width="{w}" height="{h}" fill="url(#{dots})" opacity="{op}"/>'


def rays(cx, cy, r, n, color, op):
    d = ""
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
        d += "M%d %dL%.0f %.0fL%.0f %.0fZ" % (cx, cy, cx + r * math.cos(a), cy + r * math.sin(a), cx + r * math.cos(b), cy + r * math.sin(b))
    return f'<path d="{d}" fill="{color}" opacity="{op}"/>'


def city(w, base, seed, lo, hi, fill, lit=None):
    rnd, x, s, wins = random.Random(seed), -10, "", ""
    while x < w:
        bw, bh = rnd.randint(60, 120), rnd.randint(lo, hi)
        s += f'<rect x="{x}" y="{base-bh}" width="{bw}" height="{bh+60}"/>'
        if rnd.random() < .35:
            s += f'<rect x="{x+bw//2-3}" y="{base-bh-40}" width="6" height="42"/>'
        if lit:
            for wy in range(base - bh + 18, base + 20, 30):
                for wx in range(x + 14, x + bw - 18, 24):
                    if rnd.random() < .33:
                        wins += f'M{wx} {wy}h11v15h-11z'
        x += bw + rnd.choice((0, 0, 8))
    return f'<g fill="{fill}">{s}</g>' + (f'<path d="{wins}" fill="{lit}"/>' if lit else "")


def cover():
    b = bg(1200, 600, BLUE) + rays(935, 290, 1100, 22, WHITE, .10)
    b += f'<circle cx="935" cy="290" r="232" fill="{YEL}" stroke="{INK}" stroke-width="8"/><circle cx="935" cy="290" r="228" fill="url(#dot)" opacity=".12"/>'
    b += city(1200, 600, 4, 90, 210, NIGHT) + city(1200, 600, 11, 30, 125, INK, YEL)
    b += web(0, 0, [70, 130, 200, 280], 6, 0, 90, .84, WHITE, 4, .9)
    b += f'<g class="swing"><g transform="translate(940 84)">{hero()}</g></g>'
    b += '<g transform="rotate(-5 330 300)">'
    b += caption(["Your friendly neighborhood developer"], 74, 172, 36, YEL)
    b += title("Sanskar", 66, 392, 186, WHITE, RED, 16) + "</g>"
    b += caption(["AI that sees, tools for video editors,", "and one very stubborn game of Tetris"], 70, 462, 33)
    css = (".swing{transform-origin:940px -500px;animation:s 5s ease-in-out infinite alternate}"
           "@keyframes s{from{transform:rotate(-2deg)}to{transform:rotate(2deg)}}"
           ".eyes{transform-origin:0 -4px;animation:b 7s infinite}"
           "@keyframes b{0%,90%,100%{transform:scaleY(1)}93%,96%{transform:scaleY(.45)}}"
           "@media (prefers-reduced-motion:reduce){.swing,.eyes{animation:none}}")
    page("cover.svg", 1200, 600, "Comic cover: a masked web-slinger hangs upside down over a city beside the name Sanskar", b, css)


def bubble(x, y, w, h, tail, fill=WHITE):
    return (f'<path d="{tail}" fill="{fill}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{h}" fill="{fill}" stroke="{INK}" stroke-width="6"/>'
            f'<path d="{tail}" fill="{fill}"/>')


def repairdesk():
    b = bg(1200, 440, RED) + rays(1050, 190, 1300, 20, DEEP, .5)
    # leaking tap
    b += (f'<g stroke="{INK}" stroke-width="7" stroke-linejoin="round"><path d="M1200 128H1072Q1012 128 1012 188V214H1062V194Q1062 178 1080 178H1200Z" fill="#c9d3e6"/>'
          f'<path d="M1092 128V98H1124V128" fill="#c9d3e6"/><rect x="1056" y="76" width="104" height="24" rx="12" fill="{BLUE}"/><rect x="1004" y="208" width="66" height="20" fill="#9fabc4"/>')
    for y, k in ((262, .8), (318, 1.1)):
        b += f'<path transform="translate(1037 {y}) scale({k})" d="M0-22C12-4 18 4 18 14A18 18 0 0 1-18 14C-18 4-12-4 0-22Z" fill="#7fd4ff"/>'
    b += f'<path d="M950 440Q960 384 1037 384Q1114 384 1124 440Z" fill="#7fd4ff"/></g>'
    b += bubble(790, 128, 178, 74, "M900 150L990 196L860 186Z")
    b += text("नळ गळतोय!", 790, 146, 54, INK, "middle", 0, DEVA)
    b += caption(["The tap is leaking!"], 676, 262, 40, YEL)
    b += f'<path d="M770 210V244M752 230L770 250L788 230" fill="none" stroke="{WHITE}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
    b += title("RepairDesk", 50, 142, 108, WHITE, NIGHT, 10)
    b += caption(["Scan the QR code on your flat, describe", "the problem in your own language, and", "track the repair until it's fixed."], 52, 226, 32)
    page("repairdesk.svg", 1200, 440, "RepairDesk: a leaking tap reported in Marathi and translated to English", b)


def magicmask():
    b = bg(600, 500, BLUE)
    sq = "".join(f"M{x} {y}h30v30h-30z" for y in range(120, 360, 30) for x in range(150, 450, 30) if (x + y) // 30 % 2)
    b += f'<rect x="150" y="120" width="300" height="240" fill="{WHITE}"/><path d="{sq}" fill="#c3cbe0"/><rect x="150" y="120" width="300" height="240" fill="none" stroke="{INK}" stroke-width="7"/>'
    b += f'<g transform="translate(300 238) scale(1.22)"><path d="{HEAD}" fill="none" stroke="{WHITE}" stroke-width="30"/><path d="{HEAD}" fill="none" stroke="{INK}" stroke-width="4" stroke-dasharray="10 8" transform="scale(1.19)"/></g>'
    b += mask("translate(300 238) scale(1.22)")
    b += f'<path d="M392 262l0 74 18-16 14 30 17-8-14-29 24-3z" fill="{YEL}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    b += title("MagicMaskAI", 36, 92, 72, WHITE, RED, 8)
    b += caption(["Click a subject once. AI cuts it out", "of the whole DaVinci Resolve clip."], 36, 382, 30)
    page("magicmask.svg", 600, 500, "MagicMaskAI: a web-slinger mask cut out onto a transparent checkerboard", b)


def mars():
    b = bg(600, 500, "#c8431d")
    rnd = random.Random(8)
    S, X, Y = 84, 48, 118
    for r in range(3):
        for c in range(6):
            x, y = X + c * S, Y + r * S
            col = rnd.choice(("#e8743a", "#d9602b", "#f08c4e"))
            b += f'<rect x="{x}" y="{y}" width="{S-8}" height="{S-8}" fill="{col}" stroke="{INK}" stroke-width="4"/>'
            if (r, c) == (1, 3):
                continue
            for _ in range(2):
                cr = rnd.randint(7, 15)
                cx, cy = x + rnd.randint(cr + 5, S - 13 - cr), y + rnd.randint(cr + 5, S - 13 - cr)
                b += f'<circle cx="{cx}" cy="{cy}" r="{cr}" fill="#8f2c12"/><circle cx="{cx+2}" cy="{cy+3}" r="{cr*.72:.0f}" fill="#b84a22"/>'
    cx, cy = X + 3 * S + 38, Y + S + 38
    burst = "".join("%s%.0f %.0f" % ("M" if i == 0 else "L", cx + (88 if i % 2 else 64) * math.cos(i * math.pi / 14), cy + (88 if i % 2 else 64) * math.sin(i * math.pi / 14)) for i in range(28)) + "Z"
    b += f'<path d="{burst}" fill="{YEL}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    b += (f'<g transform="translate({cx} {cy}) scale(1.75)" fill="{INK}" stroke="{INK}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><ellipse cy="5" rx="7" ry="10"/><circle cy="-8" r="5"/>'
          '<path fill="none" d="M4-6L16-14L15-26M5-1L22-6L28-14M5 4L21 8L26 18M4 9L13 18L11 28M-4-6L-16-14L-15-26M-5-1L-22-6L-28-14M-5 4L-21 8L-26 18M-4 9L-13 18L-11 28"/></g>')
    b += title("Mars anomalies", 36, 92, 72, WHITE, NIGHT, 8)
    b += caption(["Spider-sense for orbital photos: finds", "the odd one out in 10,400 Mars crops."], 36, 382, 30)
    page("mars.svg", 600, 500, "Mars anomaly detection: one strange tile stands out in a grid of craters", b)


def downloader():
    b = bg(600, 500, YEL)
    b += web(600, 60, [70, 130, 200, 280, 370], 7, 90, 190, .86, INK, 4)
    for x, y, rot, col in ((330, 232, -10, RED), (190, 268, 7, BLUE)):
        holes = "".join(f'<rect x="{-88+i*30}" y="{yy}" width="16" height="12" rx="2" fill="{WHITE}"/>' for i in range(6) for yy in (-68, 56))
        b += (f'<g transform="translate({x} {y}) rotate({rot})"><rect x="-100" y="-78" width="200" height="156" rx="8" fill="{INK}" stroke="{WHITE}" stroke-width="5"/>'
              f'{holes}<rect x="-88" y="-46" width="176" height="92" fill="{col}"/><path d="M-18-28L30 0L-18 28Z" fill="{WHITE}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/></g>')
    b += f'<path d="M424 190Q500 160 600 60M412 160Q500 120 600 60M432 226Q520 170 600 60" fill="none" stroke="{INK}" stroke-width="13"/><path d="M424 190Q500 160 600 60M412 160Q500 120 600 60M432 226Q520 170 600 60" fill="none" stroke="{WHITE}" stroke-width="6"/>'
    b += title("Video downloader", 36, 92, 72, WHITE, RED, 8)
    b += caption(["Paste a link and the video lands in", "your DaVinci Resolve media pool."], 36, 382, 30)
    page("downloader.svg", 600, 500, "Video downloader for DaVinci Resolve: web lines reel in film clips", b)


def visionx():
    b = bg(600, 500, NIGHT, "dotw", .10)
    b += f'<path d="M150 236L600 96V400Z" fill="{YEL}" opacity=".9"/><path d="M150 236L600 96V400Z" fill="url(#dot)" opacity=".10"/>'
    b += (f'<g stroke="{INK}" stroke-width="7" stroke-linejoin="round"><path d="M120 300L92 360H190L162 300Z" fill="#9fabc4"/><circle cx="141" cy="236" r="78" fill="{RED}"/>'
          f'<circle cx="141" cy="236" r="50" fill="{WHITE}"/><circle cx="141" cy="236" r="27" fill="{INK}"/></g><circle cx="152" cy="225" r="8" fill="{WHITE}"/>')
    b += web(141, 236, [62, 74], 16, 0, 360, .95, INK, 2.5) + f'<circle cx="141" cy="236" r="50" fill="{WHITE}" stroke="{INK}" stroke-width="7"/><circle cx="141" cy="236" r="27" fill="{INK}"/><circle cx="152" cy="225" r="8" fill="{WHITE}"/>'
    b += (f'<g transform="translate(436 246) rotate(-58)" fill="none" stroke="{INK}" stroke-width="19" stroke-linecap="round" stroke-linejoin="round"><circle cy="-62" r="13" fill="{INK}"/>'
          '<path d="M0-34V18M0-28L34-48L50-26M0-28L-30-4L-46-24M0 18L30 40L22 72M0 18L-22 50L-50 56"/></g>')
    b += f'<path d="M352 196V160H388M500 160H536V196M536 296V332H500M388 332H352V296" fill="none" stroke="{RED}" stroke-width="11"/>'
    b += title("VisionX", 36, 92, 72, WHITE, RED, 8)
    b += caption(["Watches a webcam live and sends", "what it detects to a dashboard."], 36, 382, 30)
    page("visionx.svg", 600, 500, "VisionX: a webcam spots a person falling", b)


def tetris():
    b = bg(1200, 440, "#4aa3f0") + rays(860, 440, 1200, 24, WHITE, .13)
    C, base = 40, 426
    cols = {"r": RED, "b": BLUE, "y": YEL, "w": WHITE, "n": "#6b3fd4"}

    def cell(x, y, k):
        return (f'<rect x="{x}" y="{y}" width="{C}" height="{C}" fill="{cols[k]}" stroke="{INK}" stroke-width="5"/>'
                f'<rect x="{x+11}" y="{y+11}" width="18" height="18" fill="{INK}" opacity=".22"/>')
    # Skyline, bottom row first; each letter is a colour in cols.
    rows = ["rrrrbbyyw.nnnybb", "bbnnn.yywwrrnybb", "bb.n....w.rr.yy.", "................"]
    for r, row in enumerate(rows):
        for c, k in enumerate(row):
            if k != ".":
                b += cell(546 + c * C, base - (r + 1) * C, k)
    x, y = 906, 150
    b += f'<path d="M{x+60} 0V{y}" stroke="{INK}" stroke-width="11"/><path d="M{x+60} 0V{y}" stroke="{WHITE}" stroke-width="5"/>'
    b += "".join(cell(x + i * C, y + j * C, "r") for i, j in ((1, 0), (0, 1), (1, 1), (2, 1)))
    b += f'<g transform="translate(660 -50) scale(.72)">{hero()}</g>'
    b += title("Tetris", 50, 142, 108, WHITE, RED, 10)
    b += caption(["Built from scratch in C++17 on the", "raw Windows API. Undo included,", "for when you drop it wrong."], 52, 226, 32)
    page("tetris.svg", 1200, 440, "Tetris: a city skyline built from falling blocks", b)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (cover, repairdesk, magicmask, mars, downloader, visionx, tetris):
        f()
