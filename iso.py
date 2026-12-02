"""iso.py v1.2 - isometric illustration kit (SVG -> PNG/GIF/MP4).
World: x goes down-right, y goes down-left, z up. Visible faces: top, +y (left), +x (right).
Depth rule: painter sort by key (default x+y of footprint centre); smaller = drawn first.
"""
import math, re, io, os, subprocess, random

C30, S30 = math.cos(math.radians(30)), 0.5
PAL = dict(navy="#15325B", blue="#0862A3", sky="#3BA6DE", pale="#CEDFEC", red="#EC1C24", org="#FF9200",
           green="#2E9A5A", brown="#9A6A3A", yellow="#F2B705", dark="#1F2A3A", steel="#7E95AC", white="#FFFFFF")
NAVY, BLUE, SKY, RED, ORG, GREEN, YEL = PAL["navy"], PAL["blue"], PAL["sky"], PAL["red"], PAL["org"], PAL["green"], PAL["yellow"]
GHOST = ("#FFE6C2", "#F5D7A8", "#F0C890")          # construction / planned
NEW_ROOF = {"#AFC0D1": "#FFC98A", "#C3CFDB": "#FFD9A6", "#E2E9F0": "#FFE6C8", "#DDE5ED": "#FFE3C2", "#CEDFEC": "#FFE3C2"}
PHASE = [0.0]                                         # animation phase for smoke etc.

def shade(c, f):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))

def _lg(i, a, b, c):
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{a}"/><stop offset="0.45" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient>'
DEFS = "<defs>" + "".join([
    _lg("gMetal", "#8496A9", "#D9E2EB", "#6D7F93"), _lg("gWhite", "#B9C6D3", "#FFFFFF", "#A3B2C2"),
    _lg("gStack", "#7A8696", "#C7CFD8", "#5D6978"), _lg("gBlue", "#0B4E86", "#3BA6DE", "#084A80"),
    _lg("gNavy", "#0E2445", "#2D5A8F", "#0E2445"), _lg("gRed", "#A3121A", "#F0444B", "#9C1018"),
    _lg("gOrg", "#C45E00", "#FFB347", "#B85400")]) + \
    '<radialGradient id="gMolten"><stop offset="0" stop-color="#FFE9A8"/><stop offset="0.5" stop-color="#FF9200"/><stop offset="1" stop-color="#EC1C24"/></radialGradient>' \
    '<radialGradient id="gBulb"><stop offset="0" stop-color="#FFF6C8"/><stop offset="0.6" stop-color="#FFD34D"/><stop offset="1" stop-color="#FF9200"/></radialGradient>' \
    '<radialGradient id="gGlow"><stop offset="0" stop-color="#FFE38A" stop-opacity="0.8"/><stop offset="1" stop-color="#FFE38A" stop-opacity="0"/></radialGradient></defs>'
FONT_H, FONT_B = "Arial Black, Arial", "Arial"

# ======================================================================= scene / zone
class Scene:
    def __init__(self, W=2400, H=1350):
        self.W, self.H, self.groups, self.over, self.under, self._uid = W, H, {}, [], [], 0
    def zone(self, ox, oy, s, group=None, swap=False):
        z = Zone(self, ox, oy, s, swap)
        self.groups.setdefault(group or f"_z{len(self.groups)}", []).append(z)
        return z
    def uid(self, p="id"):
        self._uid += 1; return f"{p}{self._uid}"
    def svg(self, progress=None):
        """progress: {group_name: 0..1} -> only first fraction of items (build-up animation)."""
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W} {self.H}" width="{self.W}" height="{self.H}">', DEFS]
        out += self.under
        for g, zones in self.groups.items():
            items = []
            for z in zones:
                n = len(z.items) if progress is None else int(round(len(z.items) * max(0, min(1, progress.get(g, 1)))))
                items += z.items[:n]
            for _, sh in sorted(items, key=lambda q: q[0]):
                out += sh
        out += self.over + ["</svg>"]
        return re.sub(r"&(?!amp;|#|lt;|gt;)", "&amp;", "\n".join(out))

class Zone:
    def __init__(self, sc, ox, oy, s, swap=False):
        self.sc, self.ox, self.oy, self.s, self.swap, self.items = sc, ox, oy, s, swap, []
    def P(self, x, y, z=0):
        if self.swap: x, y = y, x
        return (self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * S30 * self.s - z * self.s)
    def pts(self, pts): return " ".join(f"{a:.1f},{b:.1f}" for a, b in (self.P(*p) for p in pts))
    def poly(self, pts, fill, stroke=None, sw=1.2, extra=""):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        return f'<polygon points="{self.pts(pts)}" fill="{fill}"{st}{extra}/>'
    def line(self, a, b, col, sw=1, extra=""):
        (x1, y1), (x2, y2) = self.P(*a), self.P(*b)
        return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"{extra}/>'
    def push(self, depth, shapes):
        self.items.append((depth, shapes)); return shapes
    def group(self, depth):
        """with z.group(d): ...  -> everything drawn inside is merged into ONE item at depth d."""
        zone = self
        class _G:
            def __enter__(s): s.n = len(zone.items)
            def __exit__(s, *a):
                new = zone.items[s.n:]; del zone.items[s.n:]
                zone.push(depth, [e for _, sh in sorted(new, key=lambda q: q[0]) for e in sh])
        return _G()
    def recolor(self, mapping, start=0):
        for k in range(start, len(self.items)):
            d, sh = self.items[k]
            for a, b in mapping.items():
                sh = [e.replace(f'fill="{a}"', f'fill="{b}"') for e in sh]
            self.items[k] = (d, sh)
    # ---------------------------------------------------------------- primitives
    def box(self, x, y, z, w, d, h, top="#C3CFDB", left="#6C8299", right="#8EA3B8", depth=None, ghost=False, stroke=None):
        if ghost: top, left, right = GHOST
        ex = ' stroke-dasharray="5 4" fill-opacity="0.4"' if ghost else ""
        sk = ORG if ghost else stroke
        sh = [self.poly([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], left, sk, 1.2, ex),
              self.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], right, sk, 1.2, ex),
              self.poly([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], top, sk, 1.2, ex)]
        if depth is not False: self.push(x + y + (w + d) / 2 if depth is None else depth, sh)
        return sh
    def cyl(self, cx, cy, z, r, h, body="url(#gMetal)", top="#E8EEF4", rings=0, ring_col="#7D8A99", cap=None, ghost=False, depth=None):
        X, Y0 = self.P(cx, cy, z); _, Y1 = self.P(cx, cy, z + h)
        rx, ry = r * self.s * 1.2247, r * self.s * 0.7071
        if ghost: body, top = GHOST[1], GHOST[0]
        ex = f' stroke="{ORG}" stroke-width="1.2" stroke-dasharray="5 4" fill-opacity="0.35"' if ghost else ""
        sh = [f'<path d="M{X-rx:.1f},{Y1:.1f} L{X-rx:.1f},{Y0:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X+rx:.1f},{Y0:.1f} L{X+rx:.1f},{Y1:.1f} Z" fill="{body}"{ex}/>']
        for i in range(1, rings + 1):
            yy = Y0 + (Y1 - Y0) * i / (rings + 1)
            sh.append(f'<path d="M{X-rx:.1f},{yy:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X+rx:.1f},{yy:.1f}" fill="none" stroke="{ring_col}" stroke-width="1"/>')
        sh.append(f'<ellipse cx="{X:.1f}" cy="{Y1:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{top}"{ex}/>')
        if cap: sh.append(f'<ellipse cx="{X:.1f}" cy="{Y1:.1f}" rx="{rx*.55:.1f}" ry="{ry*.55:.1f}" fill="{cap}"/>')
        if depth is not False: self.push(cx + cy if depth is None else depth, sh)
        return sh
    def prism(self, x, y, L, w, h, z0=0, cols=("#B4553A", "#8C3B26", "#C96B4E"), ghost=False, depth=None):
        """Ridge pile (stockpile, coal, mountain range) along x."""
        if ghost: cols = (GHOST[1], GHOST[2], GHOST[0])
        ex = f' stroke="{ORG}" stroke-dasharray="5 4" fill-opacity="0.4"' if ghost else ""
        sh = [self.poly([(x, y + w, z0), (x + L, y + w, z0), (x + L - .5, y + w / 2, z0 + h), (x + .5, y + w / 2, z0 + h)], cols[1], extra=ex),
              self.poly([(x, y, z0), (x + .5, y + w / 2, z0 + h), (x + L - .5, y + w / 2, z0 + h), (x + L, y, z0)], cols[2], extra=ex),
              self.poly([(x + L, y, z0), (x + L, y + w, z0), (x + L - .5, y + w / 2, z0 + h)], cols[0], extra=ex)]
        return self.push(x + y + (L + w) / 2 if depth is None else depth, sh)
    def peak(self, x, y, L, w, h, z0=0, cols=("#3E8E5A", "#2D6E45"), snow=True, depth=None):
        sh = [self.poly([(x, y + w, z0), (x + L, y + w, z0), (x + L * .55, y + w * .5, z0 + h)], cols[1]),
              self.poly([(x + L, y, z0), (x + L, y + w, z0), (x + L * .55, y + w * .5, z0 + h)], cols[0])]
        if snow: sh.append(self.poly([(x + L * .55, y + w * .5, z0 + h), (x + L * .62, y + w * .55, z0 + h * .8), (x + L * .48, y + w * .6, z0 + h * .8)], "#E8EEF4"))
        return self.push(x + y - 60 if depth is None else depth, sh)
    def flat(self, x0, y0, w, d, fill, z=0.02, depth=-900, stroke=None, extra=""):
        return self.push(depth, [self.poly([(x0, y0, z), (x0 + w, y0, z), (x0 + w, y0 + d, z), (x0, y0 + d, z)], fill, stroke, 2, extra)])

# ======================================================================= details
def windows(z, x, y, w, d, zb, h, n, face="left", rows=1, col="#9FC6E6", depth=None):
    sh, L = [], (w if face == "left" else d)
    for r in range(rows):
        z0 = zb + h * (0.25 + r * 0.8 / rows); z1 = z0 + h * 0.35 / rows
        for i in range(n):
            a = i * L / n + L / n * .25; b = (i + 1) * L / n - L / n * .25
            q = [(x + a, y + d, z0), (x + b, y + d, z0), (x + b, y + d, z1), (x + a, y + d, z1)] if face == "left" else \
                [(x + w, y + a, z0), (x + w, y + b, z0), (x + w, y + b, z1), (x + w, y + a, z1)]
            sh.append(z.poly(q, col))
    return z.push(x + y + (w + d) / 2 + .01 if depth is None else depth, sh)

def building(z, x, y, w, d, h, wall=BLUE, top="#FFFFFF", win=None, ghost=False):
    """Office / plant hall with windows on both visible faces."""
    if ghost: return z.box(x, y, 0, w, d, h, ghost=True)
    z.box(x, y, 0, w, d, h, top, wall, shade(wall, 1.25))
    rows = max(1, int(h / 1.6))
    windows(z, x, y, w, d, 0, h, max(2, int(w * 1.1)), "left", rows, win or "#9FC6E6")
    windows(z, x, y, w, d, 0, h, max(2, int(d * 1.1)), "right", rows, win or "#9FC6E6")

def tree(z, x, y, k=0.9):
    X, Y = z.P(x, y); s = z.s * k
    return z.push(x + y, [f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="{s*.55:.1f}" ry="{s*.28:.1f}" fill="#0B1F3A" opacity="0.3"/>',
                          f'<rect x="{X-1.5:.1f}" y="{Y-s*.9:.1f}" width="3" height="{s*.9:.1f}" fill="#5B4636"/>',
                          f'<circle cx="{X:.1f}" cy="{Y-s*1.15:.1f}" r="{s*.5:.1f}" fill="#2E8B57"/>',
                          f'<circle cx="{X-s*.18:.1f}" cy="{Y-s*1.3:.1f}" r="{s*.28:.1f}" fill="#3FA86B"/>'])

def worker(z, x, y, zb=0, col=ORG, load=None, depth=None):
    X, Y = z.P(x, y, zb)
    sh = [f'<rect x="{X-2.2:.1f}" y="{Y-9:.1f}" width="4.4" height="6" rx="1" fill="{col}"/>',
          f'<rect x="{X-2:.1f}" y="{Y-3.5:.1f}" width="1.6" height="3.5" fill="#1F2A3A"/>',
          f'<rect x="{X+.4:.1f}" y="{Y-3.5:.1f}" width="1.6" height="3.5" fill="#1F2A3A"/>',
          f'<circle cx="{X:.1f}" cy="{Y-10.8:.1f}" r="2" fill="#E0B48F"/>',
          f'<path d="M{X-2.4:.1f},{Y-11.3:.1f} A2.4,2.2 0 0 1 {X+2.4:.1f},{Y-11.3:.1f} Z" fill="#FFFFFF"/>']
    if load: sh.append(f'<rect x="{X-6:.1f}" y="{Y-19:.1f}" width="12" height="6" rx="1" fill="{load}" stroke="#FFFFFF" stroke-width="1"/>')
    return z.push(x + y + .2 if depth is None else depth, sh)

def person(z, x, y, zb=0, col=NAVY, k=1.0):
    body = {NAVY: "url(#gNavy)", RED: "url(#gRed)"}.get(col, "url(#gBlue)")
    with z.group(x + y + .5):
        z.cyl(x, y, zb, .42 * k, 1.3 * k, body=body, top=shade(col, 1.3))
        X, Y = z.P(x, y, zb + 1.75 * k); r = .42 * k * z.s
        z.push(0, [f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{r*.95:.1f}" fill="#F1C9A5"/>',
                   f'<path d="M{X-r:.1f},{Y-1:.1f} A{r:.1f},{r*.95:.1f} 0 0 1 {X+r:.1f},{Y-1:.1f} Z" fill="#2B2F36"/>'])

def smoke(z, x, y, h, n=5, k=1.0):
    X, Y = z.P(x, y, h); out = []
    for i in range(n):
        q = (i + PHASE[0]) % n
        out.append(f'<circle cx="{X+q*7*k+3:.1f}" cy="{Y-6-q*10*k:.1f}" r="{(4+q*2.6)*k:.1f}" fill="#E8EEF4" opacity="{max(0,.6-q*.12):.2f}"/>')
    return out

def stack(z, x, y, h, r=.45, smoke_on=True, striped=False, ghost=False):
    """Chimney. striped=True -> red/white PLTU chimney."""
    if ghost: return z.cyl(x, y, 0, r, h, ghost=True)
    if not striped:
        sh = z.cyl(x, y, 0, r, h, body="url(#gStack)", top="#5A6573", rings=3, ring_col=RED, depth=False)
    else:
        X0, Y0 = z.P(x, y); _, Y1 = z.P(x, y, h); rx, ry = r * z.s * 1.2247, r * z.s * .7071
        sh = [f'<path d="M{X0-rx:.1f},{Y1:.1f} L{X0-rx:.1f},{Y0:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X0+rx:.1f},{Y0:.1f} L{X0+rx:.1f},{Y1:.1f} Z" fill="url(#gWhite)"/>']
        for i in range(1, 7, 2):
            a = Y0 + (Y1 - Y0) * i / 7; b = Y0 + (Y1 - Y0) * (i + 1) / 7
            sh.append(f'<path d="M{X0-rx:.1f},{a:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X0+rx:.1f},{a:.1f} L{X0+rx:.1f},{b:.1f} A{rx:.1f},{ry:.1f} 0 0 1 {X0-rx:.1f},{b:.1f} Z" fill="#E0352B"/>')
        sh += [f'<ellipse cx="{X0:.1f}" cy="{Y1:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#C42A22"/>',
               f'<ellipse cx="{X0:.1f}" cy="{Y1:.1f}" rx="{rx*.6:.1f}" ry="{ry*.6:.1f}" fill="#2B2F36"/>']
    if smoke_on: sh += smoke(z, x, y, h, k=1.0 + .4 * striped)
    return z.push(x + y, sh)

def truck(z, x, y, cargo="#B4553A", cab=YEL, along="x"):
    with z.group(x + y + 2):
        if along == "x":
            z.box(x, y, .3, 2.4, 1.2, 1.0, cargo, shade(cargo, .78), shade(cargo, .9)); z.box(x + 2.5, y, .3, 1, 1.2, 1.3, cab, shade(cab, .8), shade(cab, .9))
            wh = [(x + .5, y + 1.2), (x + 2.9, y + 1.2)]
        else:
            z.box(x, y, .3, 1.2, 2.4, 1.0, cargo, shade(cargo, .78), shade(cargo, .9)); z.box(x, y + 2.5, .3, 1.2, 1, 1.3, cab, shade(cab, .8), shade(cab, .9))
            wh = [(x + 1.2, y + .5), (x + 1.2, y + 2.9)]
        z.push(9, [f'<circle cx="{z.P(a,b,.3)[0]:.1f}" cy="{z.P(a,b,.3)[1]:.1f}" r="3" fill="#1F2A3A"/>' for a, b in wh])

def ship(z, x, y, L=12, cargo="#F1F4F7"):
    """Bulk carrier along +x. For a ship heading along y use a swap zone: scene.zone(ox,oy,s,swap=True)."""
    with z.group(x + y + L):
        z.push(0, [z.poly([(x, y + 2.4, 0), (x + L, y + 2.4, 0), (x + L + 1.5, y + 1.2, 0), (x + L + 1.5, y + 1.2, 1.2), (x + L, y + 2.4, 1.2), (x, y + 2.4, 1.2)], RED),
                   z.poly([(x, y, 1.2), (x + L, y, 1.2), (x + L + 1.5, y + 1.2, 1.2), (x + L, y + 2.4, 1.2), (x, y + 2.4, 1.2)], "#E4EAF0"),
                   z.poly([(x, y + 2.4, .9), (x + L, y + 2.4, .9), (x + L, y + 2.4, 1.2), (x, y + 2.4, 1.2)], NAVY)])
        for i in range(int((L - 3) / 2.2)):
            z.box(x + 1.5 + i * 2.2, y + .4, 1.2, 1.8, 1.6, .5, cargo, "#AEB9C5", "#C7D0DA", depth=1)
        z.box(x - .2, y + .3, 1.2, 1.4, 1.8, 1.6, "#FFFFFF", "#AEB9C5", "#D5DDE5", depth=2)

def crane(z, x, y, h=12, arm=9, along="x"):
    with z.group(x + y + .6):
        sh = []
        for dx, dy in ((0, 0), (.6, 0), (0, .6), (.6, .6)): sh.append(z.line((x + dx, y + dy, 0), (x + dx, y + dy, h), YEL, 1.3))
        for k in range(int(h)): sh += [z.line((x, y, k), (x + .6, y, k + 1), YEL, .7), z.line((x, y + .6, k + 1), (x, y, k), YEL, .7)]
        a, b = ((x - 3, y + .3), (x + arm, y + .3)) if along == "x" else ((x + .3, y - 3), (x + .3, y + arm))
        hk = (x + arm * .7, y + .3) if along == "x" else (x + .3, y + arm * .7)
        sh += [z.line((*a, h), (*b, h), YEL, 2), z.line((x + .3, y + .3, h + 2), (*b, h), YEL, .8), z.line((*hk, h), (*hk, h * .4), "#1F2A3A", .8)]
        z.push(0, sh); z.box(hk[0] - .4, hk[1] - .3, h * .4 - .6, .8, .6, .6, ORG, "#C66F00", "#E08200", depth=1)

def pylon(z, x, y, h=7.5):
    sh = [z.line((x - .5, y, 0), (x, y, h), "#8A99AA", 1.2), z.line((x + .5, y, 0), (x, y, h), "#8A99AA", 1.2),
          z.line((x - 1.2, y, h * .8), (x + 1.2, y, h * .8), "#8A99AA", 1.2), z.line((x - .9, y, h * .6), (x + .9, y, h * .6), "#8A99AA", 1)]
    z.push(x + y, sh); return z.P(x - 1.2, y, h * .8), z.P(x + 1.2, y, h * .8)

def wires(z, towers, depth=20):
    sh = []
    for a, b in zip(towers, towers[1:]):
        for i in (0, 1):
            sh.append(f'<path d="M{a[i][0]:.1f},{a[i][1]:.1f} Q{(a[i][0]+b[i][0])/2:.1f},{(a[i][1]+b[i][1])/2+10:.1f} {b[i][0]:.1f},{b[i][1]:.1f}" fill="none" stroke="#C9D6E3" stroke-width=".9"/>')
    z.push(depth, sh)

# ======================================================================= ground
def water(z, x0, y0, w, d, depth=-1000):
    z.box(x0, y0, -2.2, w, d, 1.2, "#0B66AD", "#084A80", "#063C69", depth=depth)
    rnd = random.Random(int(x0 * 7 + y0)); sh = []
    for _ in range(int(w * d / 14)):
        X, Y = z.P(rnd.uniform(x0 + 1, x0 + w - 2), rnd.uniform(y0 + 1, y0 + d - 1), -1)
        sh.append(f'<path d="M{X:.0f},{Y:.0f} q5,-3 10,0 q5,3 10,0" fill="none" stroke="#3BA6DE" stroke-width="1.2" opacity=".55"/>')
    z.push(depth + .1, sh)

def plinth(z, x0, y0, w, d, h=1.2, top="#DCE6F0", sides=("#8FA3B8", "#6E849C"), grid=4, depth=-999):
    """Island / site base. Orange sides = expansion: sides=(ORG, '#B86400')."""
    z.box(x0, y0, -h, w, d, h, top, *sides, depth=depth)
    if grid:
        g = [z.line((x0 + i * grid, y0, 0), (x0 + i * grid, y0 + d, 0), shade(top, .93), .8) for i in range(1, int(w / grid))]
        g += [z.line((x0, y0 + j * grid, 0), (x0 + w, y0 + j * grid, 0), shade(top, .93), .8) for j in range(1, int(d / grid))]
        z.push(depth + .5, g)

def road(z, x0, y0, x1, y1, wd=1.6, col="#556578", dash="#F5F7FA", depth=-997):
    horiz = y0 == y1
    q = [(x0, y0, .01), (x1, y0, .01), (x1, y0 + wd, .01), (x0, y0 + wd, .01)] if horiz else [(x0, y0, .01), (x0 + wd, y0, .01), (x0 + wd, y1, .01), (x0, y1, .01)]
    sh = [z.poly(q, col)]
    if dash:
        k = x0 if horiz else y0; end = x1 if horiz else y1
        while k < end - 1:
            sh.append(z.line((k, y0 + wd / 2, .02), (k + .8, y0 + wd / 2, .02), dash, 1) if horiz else z.line((x0 + wd / 2, k, .02), (x0 + wd / 2, k + .8, .02), dash, 1)); k += 2
    z.push(depth, sh)

def haul_road(z, path, wd=2.0):
    """Unpaved road through axis-aligned waypoints [(x,y),...]."""
    for (a, b), (c, d) in zip(path, path[1:]):
        x0, x1, y0, y1 = min(a, c), max(a, c), min(b, d), max(b, d)
        if y0 == y1: road(z, x0, y0, x1 + wd, y0, wd, "#D3A574", None, -900)
        else: road(z, x0, y0, x0, y1 + wd, wd, "#D3A574", None, -900)

def outline(z, x0, y0, w, d, col=ORG, fill=False):
    """Dashed boundary for expansion / planned area (fill=True -> 10% tint)."""
    z.flat(x0, y0, w, d, col if fill else "none", depth=-400, stroke=col, extra=' stroke-dasharray="12 7" fill-opacity="0.10"')

# ======================================================================= industrial components
def potline(z, x, y, L=20, d=3.2, h=2.6, state="done"):
    """state: done | ghost (planned) | frame (steel frame under construction)."""
    if state == "ghost": return z.box(x, y, 0, L, d, h, ghost=True)
    if state == "frame":
        with z.group(x + y + (L + d) / 2):
            sh = []
            for i in range(0, int(L) + 1, 2):
                for yy in (y, y + d): sh.append(z.line((x + i, yy, 0), (x + i, yy, h), ORG, 1.4))
                sh.append(z.line((x + i, y, h), (x + i, y + d, h), ORG, 1.1))
            for yy in (y, y + d): sh += [z.line((x, yy, h), (x + L, yy, h), ORG, 1.4), z.line((x, yy, h / 2), (x + L, yy, h / 2), "#E07F00", .8)]
            z.push(1, sh); z.box(x, y, 0, L * .35, d, h, "#B8C4D0", "#7D8DA0", "#9AA9B9", depth=0)
        return
    z.box(x, y, 0, L, d, h, "#AFC0D1", "#5F7891", "#7E95AC")
    with z.group(x + y + (L + d) / 2 + .01):
        windows(z, x, y, L, d, 0, h, int(L / 1.2), "left", col="#FFB347")
        for i in range(int(L / 2)): z.box(x + i * 2 + .3, y + d / 2 - .4, h, 1.2, .8, .45, "#E2E9F0", "#8EA2B6", "#A9B9C9")

def silo(z, x, y, r=1.2, h=7, white=True, ghost=False):
    z.cyl(x, y, 0, r, h, body="url(#gWhite)" if white else "url(#gMetal)", top="#FFFFFF", rings=4, ring_col="#9FB0C2", ghost=ghost)

def tank_grid(z, x, y, nx, ny, r=1.0, h=5, gap=2.6, body="url(#gMetal)", top="#DDE5ED", ghost_fn=None):
    """Digesters / precipitators. ghost_fn(i,j)->bool marks unfinished tanks."""
    for i in range(nx):
        for j in range(ny):
            g = ghost_fn(i, j) if ghost_fn else False
            z.cyl(x + i * gap, y + j * gap, 0, r, h, body=body, top=top, rings=0 if g else 2, ghost=g)

def ingots(z, x, y, n=3, layers=4):
    with z.group(x + y + 1.5):
        for l in range(layers):
            for i in range(n):
                if l % 2 == 0: z.box(x + i * .7, y, l * .3, .6, 1.8, .28, "#EDF1F5", "#B5C0CC", "#CDD5DE")
                else: z.box(x, y + i * .6, l * .3, 2.0, .5, .28, "#EDF1F5", "#B5C0CC", "#CDD5DE")

def pltu(z, ox, oy, ghost=False):
    """Coal power unit, footprint ~12.3 x 12.2: turbine hall, steel-frame boiler, ESP, striped chimney, coal yard, conveyor, switchyard."""
    if ghost:
        for b in [(ox, oy, 5, 4.5, 4), (ox + 5.3, oy, 3.6, 3.6, 9), (ox + 9.2, oy + .3, 2.2, 3, 4.5)]: z.box(b[0], b[1], 0, *b[2:], ghost=True)
        stack(z, ox + 11, oy + 5, 17, .75, ghost=True)
        for k in range(2): z.prism(ox, oy + 6.4 + 3 * k, 7, 2.6, 2, ghost=True)
        return
    building(z, ox, oy, 5, 4.5, 4, BLUE, "#D5DEE7")
    z.box(ox + 5.3, oy, 0, 3.6, 3.6, 9, "#B8C4D0", "#7D8DA0", "#9AA9B9")
    st = [z.line((ox + 5.3 + k * .9, oy + 3.6, 0), (ox + 5.3 + k * .9, oy + 3.6, 9), "#5F7891", 1) for k in range(5)]
    st += [z.line((ox + 8.9, oy + k * .9, 0), (ox + 8.9, oy + k * .9, 9), "#5F7891", 1) for k in range(5)]
    st += [z.line((ox + 5.3, oy + 3.6, q), (ox + 8.9, oy + 3.6, q), "#5F7891", .8) for q in range(1, 9, 2)]
    z.push(ox + oy + 7.11, st)
    z.box(ox + 9.2, oy + .3, 0, 2.2, 3, 4.5, "#C9D2DC", "#7D8DA0", "#97A6B6")
    z.box(ox + 8.9, oy + 1.2, 6.5, 2.8, 1.2, 1, "#9AA9B9", "#5F7891", "#7E95AC", depth=ox + oy + 11.6)
    stack(z, ox + 11, oy + 5, 17, .75, striped=True)
    for k in range(2): z.prism(ox, oy + 6.4 + 3 * k, 7, 2.6, 2, cols=("#3A3F47", "#23272D", "#565C66"))
    z.push(ox + oy + 12.9, [z.line((ox + 7.4, oy + 9.2, .3), (ox + 7, oy + 3.7, 7.5), "#5F7891", 6), z.line((ox + 7.4, oy + 9.2, .3), (ox + 7, oy + 3.7, 7.5), "#B8C4D0", 3)])
    for i in range(3):
        for j in range(2): z.box(ox + 8.6 + i * 1.2, oy + 8.2 + j * 1.6, 0, .6, .6, 1.1, "#B8C4D0", "#6C8299", "#8EA3B8")

def open_pit(z, x0, y0, w, d, levels=4, step=1.5, dz=.9):
    """Terraced mine pit (clipped to rim) with excavator + truck on the floor."""
    cid = z.sc.uid("pit")
    sh = [f'<clipPath id="{cid}"><polygon points="{z.pts([(x0, y0, 0), (x0 + w, y0, 0), (x0 + w, y0 + d, 0), (x0, y0 + d, 0)])}"/></clipPath>', f'<g clip-path="url(#{cid})">']
    tops = ["#D2834A", "#C4733C", "#B76632", "#A85A2A", "#9C5126"]
    for k in range(levels + 1):
        i0, j0, i1, j1, zt = x0 + k * step, y0 + k * step, x0 + w - k * step, y0 + d - k * step, -k * dz
        sh.append(z.poly([(i0 - 2, j0 - 2, zt), (i1 + 2, j0 - 2, zt), (i1 + 2, j1 + 2, zt), (i0 - 2, j1 + 2, zt)], tops[k]))
        if k < levels:
            a0, b0, a1, b1, zb = i0 + step, j0 + step, i1 - step, j1 - step, -(k + 1) * dz
            sh += [z.poly([(a0, b0, zt), (a1, b0, zt), (a1, b0, zb), (a0, b0, zb)], "#8A431B"), z.poly([(a0, b0, zt), (a0, b1, zt), (a0, b1, zb), (a0, b0, zb)], "#9C4F22")]
    ex, ey, ez = x0 + levels * step + 4, y0 + levels * step + 3, -levels * dz
    sh += z.box(ex, ey, ez, 1.6, 1.4, 1, YEL, "#C79400", "#E0A800", depth=False)
    sh += [z.line((ex + .8, ey + .7, ez + 1), (ex - 1.2, ey + 2.2, ez + 2.2), "#E0A800", 2.5), z.line((ex - 1.2, ey + 2.2, ez + 2.2), (ex - 1.8, ey + 2.6, ez + .4), "#E0A800", 2)]
    sh += z.box(ex + .5, ey + 3.2, ez + .3, 2.4, 1.2, 1, "#B4553A", "#8C3B26", "#A14A30", depth=False)
    sh += z.box(ex + 3, ey + 3.2, ez + .3, 1, 1.2, 1.3, YEL, "#C79400", "#E0A800", depth=False)
    sh += ["</g>", z.poly([(x0, y0, .02), (x0 + w, y0, .02), (x0 + w, y0 + d, .02), (x0, y0 + d, .02)], "none", "#8A431B", 1.5)]
    z.push(-950, sh)

def tailings(z, x0, y0, w, d):
    """Red-mud / tailings storage: dyked cells + dry-stack mound."""
    z.box(x0, y0, 0, w, d, .7, "#9E4A32", "#7A3A26", "#8A402A", depth=-880)
    sh = []
    for i in range(2):
        for j in range(2):
            cx, cy = x0 + .6 + i * (w / 2 - .3), y0 + .6 + j * (d / 2 - .3)
            sh.append(z.poly([(cx, cy, .71), (cx + w / 2 - .9, cy, .71), (cx + w / 2 - .9, cy + d / 2 - .9, .71), (cx, cy + d / 2 - .9, .71)], ["#B4553A", "#C96B4E", "#A84B30", "#C2603F"][i * 2 + j]))
    z.push(-879, sh)
    z.peak(x0 + w / 2, y0 + d / 2, w / 2 - .6, d / 2 - .6, 2.2, .7, cols=("#B4553A", "#8C3B26"), snow=False, depth=-878)

# ======================================================================= capability icons (for hub-and-spoke tiles, centre cx,cy, ~9x9)
def tile(z, cx, cy, col, half=4.6):
    x0, y0 = cx - half, cy - half
    z.box(x0, y0, -1.4, 2 * half, 2 * half, 1.4, "#F3F6FA", shade(col, .95), shade(col, .7), depth=cx + cy - 50)
    g = []
    for k in range(1, 6):
        t = k * 2 * half / 6
        g += [z.line((x0 + t, y0 + .4, .01), (x0 + t, y0 + 2 * half - .4, .01), "#DCE3EA", .8), z.line((x0 + .4, y0 + t, .01), (x0 + 2 * half - .4, y0 + t, .01), "#DCE3EA", .8)]
    for k in range(10):
        t = .5 + k * (2 * half - 1) / 9
        for (a, b) in ((x0 + t, y0 + 2 * half), (x0 + 2 * half, y0 + t)):
            X, Y = z.P(a, b, -.7); g.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="2" fill="#FFFFFF" opacity=".75"/>')
    z.push(cx + cy - 49.8, g)

def icon(z, kind, cx, cy, col=NAVY):
    """kind: data | factory | geology | mining | idea | people | shield | growth | esg"""
    if kind == "data":
        for i in range(3):
            x = cx - 3.2 + i * 1.5; z.box(x, cy - 3, 0, 1.2, 2.2, 3.6, "#2D5A8F", NAVY, "#1E406E")
            z.push(x + cy - 1.29, [z.line((x + .2, cy - .8, .4 + k * .5), (x + .9, cy - .8, .4 + k * .5), (SKY, "#7CF0C8")[k % 2], 1.6) for k in range(6)])
        for i, (h, c) in enumerate([(1.6, SKY), (2.8, BLUE), (4.4, RED)]): z.box(cx + .6 + i * 1.2, cy + .6, 0, .9, .9, h, shade(c, 1.2), shade(c, .85), shade(c, .65))
    elif kind == "factory":
        building(z, cx - 3.6, cy - 3.6, 4.2, 3.4, 2.6, "#8EA3B8", "#E3E9EF", "#FFB347"); stack(z, cx + .3, cy - 3.2, 6.5, .4)
        for (x, y, q) in [(cx + 1, cy + .6, 0), (cx + 2.6, cy + .6, 0), (cx + 1, cy + 2.2, 0), (cx + 1.8, cy + 1.4, 1.5)]: z.box(x, y, q, 1.4, 1.4, 1.4, "#F0444B", "#B8141C", "#8E0F16", depth=x + y + 1.4 + q)
        ingots(z, cx - 3.6, cy + 1.2, 3, 3)
    elif kind == "geology":
        for i, c in enumerate(["#6F4A2F", "#8E6240", "#B07F52", "#C9A27A"]): z.box(cx - 3.4, cy - 3.4, i * .8, 6.8, 6.8, .8, shade(c, 1.15), shade(c, .9), shade(c, .75), depth=cx + cy + i * .01)
        z.peak(cx - 3.4, cy - 3.4, 6.8, 6.8, 3.4, 3.2, cols=("#8E6240", "#6F4A2F"), snow=False, depth=cx + cy + .05)
        z.push(cx + cy + 2, [z.line((cx + 3.8, cy - 2.5, 0), (cx + 3.8, cy - 2.5, 7), YEL, 2.4), z.line((cx + 3.2, cy - 2.5, 0), (cx + 3.8, cy - 2.5, 7), YEL, 1.4)])
    elif kind == "mining":
        for i in range(3): z.box(cx - 4 + i * .9, cy - 4 + i * .9, i * .6, 3.6 - i * .6, 3.6 - i * .6, .6, "#D2834A", "#9C4F22", "#8A431B", depth=cx + cy - 3 + i * .01)
        tx, ty = cx - 2.2, cy + .4
        z.box(tx, ty, .9, 4.2, 2.6, 1.6, "#E0352B", "#B0231C", "#8E1A15"); z.box(tx + .2, ty + .2, 2.5, 3.6, 2.2, .6, "#B4553A", "#8C3B26", "#A14A30", depth=tx + ty + 3.41)
        z.box(tx + 4.3, ty + .3, .9, 1.5, 2, 2.1, YEL, "#C79400", "#E0A800")
        z.push(tx + ty + 7, sum([[f'<ellipse cx="{z.P(a,b,.6)[0]:.1f}" cy="{z.P(a,b,.6)[1]:.1f}" rx="10" ry="12" fill="#1F2A3A"/>'] for a, b in [(tx + .8, ty + 2.6), (tx + 3.6, ty + 2.6), (tx + 5.2, ty + 2.3)]], []))
    elif kind == "idea":
        z.cyl(cx, cy, 0, 2, 1); z.cyl(cx, cy, 1, 1.2, 1.6, body="url(#gNavy)", top="#3B5A80")
        X, Y = z.P(cx, cy, 2.6)
        b = [f'<circle cx="{X:.0f}" cy="{Y-62:.0f}" r="70" fill="url(#gGlow)"/>', f'<rect x="{X-14:.0f}" y="{Y-22:.0f}" width="28" height="22" rx="4" fill="#8A99AA"/>',
             f'<path d="M{X-16:.0f},{Y-24:.0f} C{X-20:.0f},{Y-40:.0f} {X-38:.0f},{Y-52:.0f} {X-38:.0f},{Y-74:.0f} A38,38 0 1 1 {X+38:.0f},{Y-74:.0f} C{X+38:.0f},{Y-52:.0f} {X+20:.0f},{Y-40:.0f} {X+16:.0f},{Y-24:.0f} Z" fill="url(#gBulb)" stroke="#E08200" stroke-width="2"/>']
        for k in range(9):
            a = math.radians(-180 + k * 22.5); b.append(f'<line x1="{X+52*math.cos(a):.0f}" y1="{Y-74+52*math.sin(a):.0f}" x2="{X+72*math.cos(a):.0f}" y2="{Y-74+72*math.sin(a):.0f}" stroke="{RED}" stroke-width="4" stroke-linecap="round"/>')
        z.push(cx + cy + 5, b)
    elif kind == "people":
        for dx, h in [(-2.6, .9), (0, 1.6), (2.6, .6)]: z.box(cx + dx - 1.2, cy - 1.2, 0, 2.4, 2.4, h, "#F3F6FA", "#8EA3B8", "#A9B9C9", depth=cx + cy + dx * .5)
        person(z, cx - 2.6, cy, .9, NAVY, 1.4); person(z, cx, cy, 1.6, RED, 1.6); person(z, cx + 2.6, cy, .6, NAVY, 1.4)
        for a, b in [(cx - 3.2, cy + 3.2), (cx + 3.2, cy + 3.2), (cx - .5, cy + 3.5)]: person(z, a, b, 0, BLUE, .9)
    elif kind == "shield":
        X, Y = z.P(cx + .5, cy + .5, 1)
        def shp(ox, oy, k=1): return (f"M{ox:.0f},{oy-96*k:.0f} L{ox+40*k:.0f},{oy-82*k:.0f} L{ox+40*k:.0f},{oy-44*k:.0f} C{ox+40*k:.0f},{oy-18*k:.0f} {ox+18*k:.0f},{oy-4*k:.0f} {ox:.0f},{oy:.0f} "
                                      f"C{ox-18*k:.0f},{oy-4*k:.0f} {ox-40*k:.0f},{oy-18*k:.0f} {ox-40*k:.0f},{oy-44*k:.0f} L{ox-40*k:.0f},{oy-82*k:.0f} Z")
        z.push(cx + cy + 6, [f'<path d="{shp(X+7,Y+4)}" fill="#0B1E3A"/>', f'<path d="{shp(X,Y)}" fill="{BLUE}"/>', f'<path d="{shp(X,Y-6,.82)}" fill="#FFFFFF"/>',
                             f'<polyline points="{X-16:.0f},{Y-50:.0f} {X-4:.0f},{Y-37:.0f} {X+18:.0f},{Y-64:.0f}" fill="none" stroke="{RED}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'])
    elif kind == "growth":
        for i, h in enumerate([1.4, 2.4, 3.6, 5.0]):
            c = [SKY, BLUE, NAVY, RED][i]; z.box(cx - 3.6 + i * 1.6, cy - .6, 0, 1.2, 1.2, h, shade(c, 1.25), shade(c, .9), shade(c, .7))
        for k in range(5): z.cyl(cx - 2.6, cy + 2.8, k * .3, .9, .3, body="url(#gOrg)", top="#FFD27A", depth=cx + cy + .2 + k * .001)
        a0, a1 = z.P(cx - 4, cy - 1, 3), z.P(cx + 3.4, cy - 1, 8.4); g = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
        z.push(cx + cy + 8, [f'<line x1="{a0[0]:.0f}" y1="{a0[1]:.0f}" x2="{a1[0]:.0f}" y2="{a1[1]:.0f}" stroke="{RED}" stroke-width="10" stroke-linecap="round"/>',
                             f'<polygon points="{a1[0]+26*math.cos(g):.0f},{a1[1]+26*math.sin(g):.0f} {a1[0]+22*math.cos(g+2.2):.0f},{a1[1]+22*math.sin(g+2.2):.0f} {a1[0]+22*math.cos(g-2.2):.0f},{a1[1]+22*math.sin(g-2.2):.0f}" fill="{RED}"/>'])
    elif kind == "esg":
        for i in range(3):
            x = cx - 3.8 + i * 1.7
            z.push(x + cy + 1.5, [z.poly([(x, cy + 1.2, .6), (x + 1.5, cy + 1.2, .6), (x + 1.5, cy + 3.4, 1.6), (x, cy + 3.4, 1.6)], "#1E406E"),
                                  z.poly([(x + .1, cy + 1.35, .65), (x + 1.4, cy + 1.35, .65), (x + 1.4, cy + 3.25, 1.55), (x + .1, cy + 3.25, 1.55)], "#3B7FC0")])
        tx, ty = cx + 2.6, cy - 2.6; (X0, Y0), (X1, Y1) = z.P(tx, ty), z.P(tx, ty, 9)
        t = [f'<polygon points="{X0-4:.0f},{Y0:.0f} {X0+4:.0f},{Y0:.0f} {X1+1.5:.0f},{Y1:.0f} {X1-1.5:.0f},{Y1:.0f}" fill="#F3F6FA" stroke="#A9B9C9"/>']
        for k in range(3):
            a = math.radians(-75 + k * 120); t.append(f'<path d="M{X1:.0f},{Y1:.0f} L{X1+52*math.cos(a)-5*math.sin(a):.0f},{Y1+52*math.sin(a)+5*math.cos(a):.0f} L{X1+56*math.cos(a):.0f},{Y1+56*math.sin(a):.0f} Z" fill="#FFFFFF" stroke="#A9B9C9"/>')
        z.push(tx + ty + 1, t)
        for a, b, k in [(cx - 2.8, cy - 2.6, 1.4), (cx - 1, cy - 3.4, 1.1), (cx + .4, cy - 1, 1.2), (cx + 3.4, cy + 2.6, 1)]: tree(z, a, b, k)

def compass_hub(z, layers=(("KESIAPAN ORGANISASI", "url(#gNavy)"), ("KEMAUAN PEGAWAI", "url(#gRed)")), r0=13.5, lh=3.6, flag=True):
    """Stacked hub: base disc + labelled foundation bands (curved text) + compass on top. Returns top z."""
    z.cyl(0, 0, -1.4, r0, 1.4, depth=-200)
    zz, r = 0, r0 - 2.1
    for i, (txt, body) in enumerate(layers):
        z.cyl(0, 0, zz, r, lh, body=body, top="#EEF2F6", depth=-199 + i)
        X, Y = z.P(0, 0, zz + lh / 2); rx, ry = r * z.s * 1.2247, r * z.s * .7071; pid = z.sc.uid("bt")
        z.push(-198.9 + i, [f'<path id="{pid}" d="M{X-rx:.1f},{Y:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X+rx:.1f},{Y:.1f}" fill="none"/>',
                            f'<text font-family="{FONT_H}" font-size="22" letter-spacing="2" fill="#FFFFFF" dominant-baseline="middle"><textPath href="#{pid}" startOffset="50%" text-anchor="middle">{txt}</textPath></text>'])
        zz += lh; r -= 2.2
    z.cyl(0, 0, zz, 7.6, .9, top="#D5DEE7", depth=-190); zf = zz + .9
    X0, Y0 = z.P(0, 0, zf); sh = [f'<ellipse cx="{X0:.1f}" cy="{Y0:.1f}" rx="{7*z.s*1.2247:.1f}" ry="{7*z.s*.7071:.1f}" fill="#FFFFFF"/>']
    for k in range(72):
        a = math.radians(k * 5); r_ = 6.25 if k % 9 == 0 else 6.55
        p0, p1 = z.P(r_ * math.cos(a), r_ * math.sin(a), zf), z.P(6.9 * math.cos(a), 6.9 * math.sin(a), zf)
        sh.append(f'<line x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" x2="{p1[0]:.1f}" y2="{p1[1]:.1f}" stroke="{RED if k % 18 == 0 else NAVY}" stroke-width="{2.5 if k % 9 == 0 else 1}"/>')
    def pt(d, L, w, c1, c2):
        px, py = -d[1], d[0]; tip = (d[0] * L, d[1] * L, zf + .02)
        return [z.poly([(0, 0, zf + .02), tip, (px * w, py * w, zf + .02)], c1), z.poly([(0, 0, zf + .02), tip, (-px * w, -py * w, zf + .02)], c2)]
    for k in range(4): sh += pt((math.cos(math.radians(k * 90)), math.sin(math.radians(k * 90))), 3.6, .9, SKY, "#1E6FB0")
    for key, d in {"U": (-.7071, -.7071), "T": (.7071, -.7071), "S": (.7071, .7071), "B": (-.7071, .7071)}.items():
        sh += pt(d, 5.6, 1.2, RED if key == "U" else NAVY, "#B8141C" if key == "U" else "#2D5A8F")
        X, Y = z.P(d[0] * 5.95, d[1] * 5.95, zf); c = RED if key == "U" else NAVY
        sh += [f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="11" fill="#FFFFFF" stroke="{c}" stroke-width="2"/>', f'<text x="{X:.1f}" y="{Y+5:.1f}" text-anchor="middle" font-family="{FONT_H}" font-size="14" fill="{c}">{key}</text>']
    Xt, Yt = z.P(0, 0, zf + 1)
    sh += [f'<circle cx="{Xt:.1f}" cy="{Yt:.1f}" r="8" fill="#FFFFFF" stroke="{NAVY}" stroke-width="3"/>', f'<circle cx="{Xt:.1f}" cy="{Yt:.1f}" r="3" fill="{RED}"/>']
    z.push(-189, sh)
    if flag:
        x, y = -.7071 * (r + 1.2), -.7071 * (r + 1.2); a, b = z.P(x, y, zz - lh), z.P(x, y, zz - lh + 6.5)
        z.push(-195, [f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#5F6B7A" stroke-width="3"/>',
                      f'<path d="M{b[0]:.1f},{b[1]:.1f} q22,-8 44,0 q22,8 44,0 l0,30 q-22,8 -44,0 q-22,-8 -44,0 Z" fill="{RED}"/>',
                      f'<path d="M{b[0]:.1f},{b[1]+15:.1f} q22,-8 44,0 q22,8 44,0 l0,15 q-22,8 -44,0 q-22,-8 -44,0 Z" fill="#FFFFFF"/>'])
    return zf

def spoke(z, px, py, col, r_in=13.6, pad=5.6, w=.55):
    d = math.hypot(px, py); ux, uy = px / d, py / d; a, b = r_in, d - pad; nx, ny = -uy * w, ux * w
    sh = [z.poly([(ux * a + nx, uy * a + ny, -.6), (ux * b + nx, uy * b + ny, -.6), (ux * b - nx, uy * b - ny, -.6), (ux * a - nx, uy * a - ny, -.6)], col, extra=' fill-opacity=".85"')]
    for k in range(int((b - a) / 1.3)):
        X, Y = z.P(ux * (a + .8 + k * 1.3), uy * (a + .8 + k * 1.3), -.55); sh.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="2.6" fill="#FFFFFF"/>')
    z.push(-300, sh)

# ======================================================================= campus / urban components (v1.1)
BLD = dict(white=("#F3F6FA", "#C9D3DE"), orange=("#EF9F6E", "#C8693A"), blue=("#7FCDEF", "#2E9BD0"),
           lightblue=("#C1E6F7", "#5BB2DE"), peach=("#F6D2B4", "#E2A075"), navy=("#5B7BA6", NAVY), grey=("#DCE3EA", "#9AA9B9"))

def pyramid(z, cx, cy, zb, r, hh, cols=("#F2C94C", "#D4A72C")):
    a = (cx, cy, zb + hh)
    return [z.poly([(cx - r, cy + r, zb), (cx + r, cy + r, zb), a], cols[0]), z.poly([(cx + r, cy - r, zb), (cx + r, cy + r, zb), a], cols[1])]

def tower(z, x, y, w, d, h, col="blue", floor_h=1.6, lit=False, crown=None, roof=True, lobby=True, depth=None):
    """Office tower / campus building with floor-by-floor window grid.
    col: key of BLD or (top_hex, wall_hex). crown: None | 'pyramid' | 'pyramid_teal' | 'stepped' | 'slab'. lit=True -> warm windows (result state)."""
    top, wall = BLD[col] if isinstance(col, str) else col
    left, right = wall, shade(wall, .8)
    pane = "#FFE08A" if lit else "#F4FAFF"; op = (".95", ".85") if lit else (".55", ".35")
    D = x + y + (w + d) / 2 if depth is None else depth
    with z.group(D):
        z.box(x, y, 0, w, d, h, top, left, right, depth=0)
        sh = []
        nf = max(1, int((h - (1.2 if lobby else 0)) / floor_h))
        for f in range(nf):
            z0 = (1.2 if lobby else 0) + f * floor_h + floor_h * .22; z1 = z0 + floor_h * .55
            for face, L, op_ in (("left", w, op[0]), ("right", d, op[1])):
                n = max(2, int(L / 1.25))
                for i in range(n):
                    a = i * L / n + L / n * .22; b = (i + 1) * L / n - L / n * .22
                    q = [(x + a, y + d, z0), (x + b, y + d, z0), (x + b, y + d, z1), (x + a, y + d, z1)] if face == "left" else \
                        [(x + w, y + a, z0), (x + w, y + b, z0), (x + w, y + b, z1), (x + w, y + a, z1)]
                    sh.append(z.poly(q, pane, extra=f' fill-opacity="{op_}"'))
            sh.append(z.line((x, y + d, (1.2 if lobby else 0) + f * floor_h), (x + w, y + d, (1.2 if lobby else 0) + f * floor_h), shade(left, .85), .7))
        if lobby:
            sh.append(z.poly([(x, y + d, 0), (x + w, y + d, 0), (x + w, y + d, 1.1), (x, y + d, 1.1)], "#2B3B52", extra=' fill-opacity=".85"'))
            m = x + w / 2
            sh.append(z.poly([(m - .8, y + d, 0), (m + .8, y + d, 0), (m + .8, y + d, .95), (m - .8, y + d, .95)], "#9FD3F2"))
            sh.append(z.poly([(x + w, y, 0), (x + w, y + d, 0), (x + w, y + d, 1.1), (x + w, y, 1.1)], "#22324A", extra=' fill-opacity=".85"'))
        z.push(1, sh)
        if lobby: z.box(m - 1.4, y + d, 1.1, 2.8, 1.0, .25, "#E8EEF4", "#8EA3B8", "#A9B9C9", depth=2)
        if roof and crown is None:
            for (bx, by, bw, bd) in ((x, y, w, .3), (x, y + d - .3, w, .3), (x, y, .3, d), (x + w - .3, y, .3, d)):
                z.box(bx, by, h, bw, bd, .35, shade(top, .92), shade(left, .9), shade(right, .9), depth=3)
            z.box(x + w * .2, y + d * .2, h, 1.8, 1.4, .9, "#F1F4F7", "#B8C4D0", "#CDD5DE", depth=4)
            z.box(x + w * .5, y + d * .45, h, 1.6, 1.3, .8, "#F1F4F7", "#B8C4D0", "#CDD5DE", depth=5)
            z.push(6, [z.line((x + w * .75, y + d * .25, h), (x + w * .75, y + d * .25, h + 2.2), "#5F6B7A", 1.5)])
        if crown == "slab":
            z.box(x + .8, y + .8, h, w - 1.6, d - 1.6, 1.0, shade(top, 1.05), shade(left, .9), shade(right, .9), depth=3)
            z.box(x - .3, y - .3, h + 1.0, w + .6, d + .6, .6, "#FFE27A", "#F2C94C", "#D4A72C", depth=4)
        elif crown in ("pyramid", "pyramid_teal"):
            z.box(x + 1.2, y + 1.2, h, w - 2.4, d - 2.4, 1.2, shade(top, 1.05), shade(left, .92), shade(right, .92), depth=3)
            cols = ("#2C7A8C", "#1E5C6B") if crown == "pyramid_teal" else ("#F2C94C", "#D4A72C")
            r = min(w, d) * .28
            z.push(4, pyramid(z, x + w / 2, y + d / 2, h + 1.2, r, r * 2.6, cols))
        elif crown == "stepped":
            z.box(x + 1.2, y + 1.2, h, w - 2.4, d - 2.4, 2.2, shade(top, 1.05), shade(left, .9), shade(right, .9), depth=3)
            z.box(x + 2.6, y + 2.6, h + 2.2, w - 5.2, d - 5.2, 2.0, shade(top, 1.1), shade(left, .82), shade(right, .82), depth=4)
            r = min(w, d) * .22
            z.push(5, pyramid(z, x + w / 2, y + d / 2, h + 4.2, r, r * 1.6))

def envelope(z, x, y, w, d, z0, z1, col=RED, depth=None):
    """Dashed wireframe target box (e.g. long-term target height) on top of a building."""
    P = [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]; ex = ' stroke-dasharray="7 6"'
    sh = [z.line((*a, zz), (*b, zz), col, 2, ex) for zz in (z0, z1) for a, b in zip(P, P[1:] + P[:1])]
    sh += [z.line((*a, z0), (*a, z1), col, 2, ex) for a in P]
    z.push(x + y + (w + d) / 2 + .05 if depth is None else depth, sh)

def steel_frame(z, x, y, w, d, h, col=NAVY, pad=.45):
    """Exoskeleton frame around a building (reinforcement / process). Back column drawn behind the building."""
    x0, y0, x1, y1, H = x - pad, y - pad, x + w + pad, y + d + pad, h + .9
    bd = x + y + (w + d) / 2
    def col_(cx, cy, dep): z.box(cx - .3, cy - .3, 0, .6, .6, H, shade(col, 1.5), col, shade(col, .8), depth=dep)
    col_(x0, y0, bd - .02)
    for (cx, cy) in ((x1, y0), (x0, y1), (x1, y1)): col_(cx, cy, bd + .06)
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for zz, sw in ((H, 4.5), (h * .55, 2.5)):
        z.push(bd + .07, [z.line((*a, zz), (*b, zz), col, sw) for a, b in zip(P, P[1:] + P[:1])])
    z.push(bd + .08, [f'<circle cx="{z.P(cx, cy, H)[0]:.1f}" cy="{z.P(cx, cy, H)[1]:.1f}" r="4" fill="{RED}"/>' for cx, cy in P])

def lamp(z, x, y, h=4.6, arm=(.9, -.9), pool=True):
    hx, hy = x + arm[0], y + arm[1]
    if pool:
        X, Y = z.P(hx, hy, 0)
        z.push(-880, [f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="{2.4*z.s:.1f}" ry="{1.35*z.s:.1f}" fill="#FFD34D" opacity=".32"/>',
                      f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="{1.3*z.s:.1f}" ry="{.75*z.s:.1f}" fill="#FFE38A" opacity=".35"/>'])
    (Xh, Yh), (Xg, Yg) = z.P(hx, hy, h - .2), z.P(hx, hy, 0)
    sh = [f'<polygon points="{Xh-6:.1f},{Yh:.1f} {Xh+6:.1f},{Yh:.1f} {Xg+1.8*z.s:.1f},{Yg:.1f} {Xg-1.8*z.s:.1f},{Yg:.1f}" fill="#FFE38A" opacity=".18"/>',
          z.line((x, y, 0), (x, y, h), "#2B2F36", 3), z.line((x, y, h), (hx, hy, h), "#2B2F36", 3)]
    sh += z.box(x - .25, y - .25, 0, .5, .5, .35, "#4A5563", "#2B2F36", "#3A3F47", depth=False)
    X, Y = z.P(hx, hy, h)
    sh += [f'<path d="M{X-9:.1f},{Y+1:.1f} L{X+9:.1f},{Y+1:.1f} L{X+5:.1f},{Y-5:.1f} L{X-5:.1f},{Y-5:.1f} Z" fill="#2B2F36"/>',
           f'<ellipse cx="{X:.1f}" cy="{Y+2:.1f}" rx="6" ry="2.6" fill="#FFD34D"/>']
    z.push(x + y + .3, sh)

def car(z, x, y, col=RED, along="x"):
    with z.group(x + y + 1.2):
        if along == "x":
            z.box(x, y, .25, 2.4, 1.1, .55, shade(col, 1.15), col, shade(col, .78)); z.box(x + .55, y + .1, .8, 1.25, .9, .45, "#BFE3F7", "#5F7891", "#7E95AC")
            wh = [(x + .5, y + 1.1), (x + 1.9, y + 1.1)]
        else:
            z.box(x, y, .25, 1.1, 2.4, .55, shade(col, 1.15), col, shade(col, .78)); z.box(x + .1, y + .55, .8, .9, 1.25, .45, "#BFE3F7", "#5F7891", "#7E95AC")
            wh = [(x + 1.1, y + .5), (x + 1.1, y + 1.9)]
        z.push(9, [f'<circle cx="{z.P(a,b,.25)[0]:.1f}" cy="{z.P(a,b,.25)[1]:.1f}" r="3.2" fill="#1F2A3A"/>' for a, b in wh])

def street(z, x0, y0, L, wd=3.6, along="x", crossings=(), col="#3A3F47"):
    """Asphalt road with dashed centre line and zebra crossings at given positions along the road."""
    if along == "x":
        q = [(x0, y0, .02), (x0 + L, y0, .02), (x0 + L, y0 + wd, .02), (x0, y0 + wd, .02)]
        dash = [z.line((t, y0 + wd / 2, .03), (t + 1, y0 + wd / 2, .03), "#FFFFFF", 1.6) for t in [x0 + .5 + 2.2 * i for i in range(int(L / 2.2))]]
        zebra = [z.poly([(c + k * .55, y0 + .3, .03), (c + k * .55 + .32, y0 + .3, .03), (c + k * .55 + .32, y0 + wd - .3, .03), (c + k * .55, y0 + wd - .3, .03)], "#FFFFFF") for c in crossings for k in range(5)]
    else:
        q = [(x0, y0, .02), (x0 + wd, y0, .02), (x0 + wd, y0 + L, .02), (x0, y0 + L, .02)]
        dash = [z.line((x0 + wd / 2, t, .03), (x0 + wd / 2, t + 1, .03), "#FFFFFF", 1.6) for t in [y0 + .5 + 2.2 * i for i in range(int(L / 2.2))]]
        zebra = [z.poly([(x0 + .3, c + k * .55, .03), (x0 + wd - .3, c + k * .55, .03), (x0 + wd - .3, c + k * .55 + .32, .03), (x0 + .3, c + k * .55 + .32, .03)], "#FFFFFF") for c in crossings for k in range(5)]
    z.push(-905, [z.poly(q, col)] + dash + zebra)

def park(z, x0, y0, w, d, gap=1.9, k=1.35):
    z.box(x0, y0, 0, w, d, .25, "#8BD46A", "#6DB34E", "#5A9E40", depth=-890)
    rnd = random.Random(int(x0 * 13 + y0))
    for i in range(int(w / gap)):
        for j in range(int(d / gap)):
            tree(z, x0 + .9 + i * gap + rnd.uniform(-.2, .2), y0 + .9 + j * gap + rnd.uniform(-.2, .2), k)

def plaza(z, x0, y0, w, d, fill="#F3F6FA"):
    sh = [z.poly([(x0, y0, .03), (x0 + w, y0, .03), (x0 + w, y0 + d, .03), (x0, y0 + d, .03)], fill)]
    sh += [z.line((x0 + i * 2, y0, .04), (x0 + i * 2, y0 + d, .04), "#E1E7EE", .8) for i in range(1, int(w / 2))]
    sh += [z.line((x0, y0 + j * 2, .04), (x0 + w, y0 + j * 2, .04), "#E1E7EE", .8) for j in range(1, int(d / 2))]
    z.push(-895, sh)

def fence(z, x0, y0, w, d, step=3.5, gaps=(), col="#4A5563"):
    """Perimeter fence. gaps: list of (edge, a, b) with edge in 'n','e','s','w' (n: y=y0, s: y=y0+d, w: x=x0, e: x=x0+w)."""
    def blocked(edge, t): return any(e == edge and a <= t <= b for e, a, b in gaps)
    edges = {"n": [(x0 + t, y0) for t in frange(0, w, step)], "s": [(x0 + t, y0 + d) for t in frange(0, w, step)],
             "w": [(x0, y0 + t) for t in frange(0, d, step)], "e": [(x0 + w, y0 + t) for t in frange(0, d, step)]}
    for e, pts in edges.items():
        pts = [p for p in pts if not blocked(e, (p[0] - x0) if e in "ns" else (p[1] - y0))]
        for p in pts: z.box(p[0] - .2, p[1] - .2, 0, .4, .4, 1.5, "#6B7685", col, shade(col, .8))
        for a, b in zip(pts, pts[1:]):
            if math.hypot(a[0] - b[0], a[1] - b[1]) <= step + .01:
                z.push((a[0] + b[0] + a[1] + b[1]) / 2 + .1, [z.line((*a, 1.3), (*b, 1.3), col, 2), z.line((*a, .7), (*b, .7), col, 1.2)])

def frange(a, b, s):
    out, t = [], a
    while t <= b + 1e-6: out.append(t); t += s
    return out

def crowd(z, x0, y0, w, d, n=40, seed=3, cols=(RED, NAVY, BLUE), k=.85):
    rnd = random.Random(seed); cols_n = len(cols)
    side = max(1, int(math.sqrt(n * w / d)))
    pts = [(x0 + (i % side + .5) * w / side + rnd.uniform(-.35, .35), y0 + (i // side + .5) * d / math.ceil(n / side) + rnd.uniform(-.35, .35)) for i in range(n)]
    for i, (px, py) in enumerate(pts): person(z, px, py, 0, cols[i % cols_n], k)

def hedge(z, x0, y0, L, along="x", step=.9, col="#3FA86B"):
    """Row of round shrubs (in front of buildings / along paths)."""
    for i in range(int(L / step)):
        x, y = (x0 + i * step, y0) if along == "x" else (x0, y0 + i * step)
        X, Y = z.P(x, y, 0); r = z.s * .42
        z.push(x + y + .05, [f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="{r*1.1:.1f}" ry="{r*.5:.1f}" fill="#0B1F3A" opacity=".18"/>',
                             f'<circle cx="{X:.1f}" cy="{Y-r*.8:.1f}" r="{r:.1f}" fill="{col}"/>', f'<circle cx="{X-r*.3:.1f}" cy="{Y-r*1.1:.1f}" r="{r*.45:.1f}" fill="#6CC48A"/>'])

def bench(z, x, y, along="x"):
    w, d = (1.6, .5) if along == "x" else (.5, 1.6)
    with z.group(x + y + 1):
        z.box(x, y, .45, w, d, .15, "#C98A3A", "#9C6418", "#B07428")
        for (a, b) in ((x + .1, y + .1), (x + w - .25, y + d - .25)): z.box(a, b, 0, .15, .15, .45, "#4A5563", "#2B2F36", "#3A3F47")

def badge(sc, X, Y, n, current=False, r=26):
    c = RED if current else NAVY
    sc.over += [f'<circle cx="{X:.0f}" cy="{Y:.0f}" r="{r+3}" fill="#FFFFFF"/>', f'<circle cx="{X:.0f}" cy="{Y:.0f}" r="{r}" fill="{c}"/>',
                f'<text x="{X:.0f}" y="{Y+r*.36:.0f}" text-anchor="middle" font-family="{FONT_B}" font-weight="700" font-size="{r*1.15:.0f}" fill="#FFFFFF">{n}</text>']

# ======================================================================= layout helpers
def ring(n, R=58, offset=None):
    """World positions for n spokes around (0,0). offset default keeps the top slot empty (room for hub flag/cranes)."""
    off = (180 / n) if offset is None else offset
    res = []
    for k in range(n):
        th = math.radians(k * 360 / n + off); u, v = R * math.sin(th), -R * math.cos(th)
        res.append(((u + v) / 2, (v - u) / 2, (k * 360 / n + off) % 360))
    return res

def label_slot(angle):
    """Where to put a label for a spoke at screen angle (0=top, clockwise): above / below / left / right."""
    if 75 <= angle <= 105: return "right"
    if 255 <= angle <= 285: return "left"
    return "above" if (angle < 90 or angle > 270) else "below"

# ======================================================================= overlays (always upright text, orthogonal leaders)
def _leader(pts, col):
    return f'<polyline points="{" ".join(f"{a:.0f},{b:.0f}" for a, b in pts)}" fill="none" stroke="{col}" stroke-width="2.5" stroke-dasharray="4 4"/>'
def _dot(x, y, col): return f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5.5" fill="{col}" stroke="#FFFFFF" stroke-width="2"/>'

def pill(sc, x, y, title, sub="", accent=SKY, num=None, anchor=None, w=None):
    """Navy pill (readable on light & dark slides). Leader is vertical (+ one horizontal elbow if needed)."""
    w = w or max(len(title) * 13.5, len(sub) * 8.6) + (78 if num else 34); h = 70 if sub else 44
    if anchor:
        ax, ay = anchor; sx = min(max(ax, x + 30), x + w - 30); sy = y + h if ay > y + h else y
        sc.over += [_leader([(sx, sy), (sx, ay), (ax, ay)], accent), _dot(ax, ay, accent)]
    sc.over.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h}" rx="{h/2.5:.0f}" fill="{NAVY}" stroke="{accent}" stroke-width="2.5"/>')
    tx = x + 20
    if num:
        sc.over += [f'<circle cx="{x+34:.0f}" cy="{y+h/2:.0f}" r="21" fill="{accent}"/>', f'<text x="{x+34:.0f}" y="{y+h/2+8:.0f}" text-anchor="middle" font-family="{FONT_H}" font-size="22" fill="#FFFFFF">{num}</text>']; tx = x + 68
    sc.over.append(f'<text x="{tx:.0f}" y="{y+(31 if sub else 29):.0f}" font-family="{FONT_H}" font-size="19" fill="#FFFFFF">{title}</text>')
    if sub: sc.over.append(f'<text x="{tx:.0f}" y="{y+54:.0f}" font-family="{FONT_B}" font-size="15" fill="#CEDFEC">{sub}</text>')

def card(sc, cx, y, title, lines, col, anchor, slot="above"):
    """White card with coloured spine. slot above/below -> vertical leader; left/right -> horizontal leader."""
    w = max(len(title) * 12.6, max([len(l) for l in lines] + [0]) * 8.2) + 44; h = 44 + 21 * len(lines)
    lx = cx - w / 2; ax, ay = anchor
    if slot in ("left", "right"): sc.over.append(_leader([(lx if slot == "right" else lx + w, ay), (ax, ay)], col))
    else: sc.over.append(_leader([(ax, y + h if slot == "above" else y), (ax, ay)], col))
    sc.over += [_dot(ax, ay, col), f'<rect x="{lx:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h}" rx="14" fill="#FFFFFF" stroke="{col}" stroke-width="2.5"/>',
                f'<rect x="{lx:.0f}" y="{y:.0f}" width="10" height="{h}" rx="5" fill="{col}"/>',
                f'<text x="{cx+5:.0f}" y="{y+30:.0f}" text-anchor="middle" font-family="{FONT_H}" font-size="18" fill="{col if col != BLUE else NAVY}">{title}</text>']
    sc.over += [f'<text x="{cx+5:.0f}" y="{y+54+i*21:.0f}" text-anchor="middle" font-family="{FONT_B}" font-size="15" fill="#3A4656">{l}</text>' for i, l in enumerate(lines)]
    return w, h

def arrow_arc(sc, p0, p2, t=1.0, text="EKSPANSI", lift=130, col=ORG):
    """Curved callout arrow (grows with t for animation) with a pill label at mid-curve."""
    mx, my = (p0[0] + p2[0]) / 2, min(p0[1], p2[1]) - lift
    q1 = (p0[0] + (mx - p0[0]) * t, p0[1] + (my - p0[1]) * t); r1 = (mx + (p2[0] - mx) * t, my + (p2[1] - my) * t)
    q2 = (q1[0] + (r1[0] - q1[0]) * t, q1[1] + (r1[1] - q1[1]) * t); d = f"M{p0[0]:.0f},{p0[1]:.0f} Q{q1[0]:.0f},{q1[1]:.0f} {q2[0]:.0f},{q2[1]:.0f}"
    g = math.atan2(q2[1] - q1[1], q2[0] - q1[0])
    sc.over += [f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="20" stroke-linecap="round"/>', f'<path d="{d}" fill="none" stroke="{col}" stroke-width="12" stroke-linecap="round"/>',
                f'<polygon points="{q2[0]+22*math.cos(g):.0f},{q2[1]+22*math.sin(g):.0f} {q2[0]+20*math.cos(g+2.4):.0f},{q2[1]+20*math.sin(g+2.4):.0f} {q2[0]+20*math.cos(g-2.4):.0f},{q2[1]+20*math.sin(g-2.4):.0f}" fill="{col}" stroke="#FFFFFF" stroke-width="3"/>']
    if t > .5 and text:
        lx, ly = .25 * p0[0] + .5 * mx + .25 * p2[0], .25 * p0[1] + .5 * my + .25 * p2[1] - 30; w = len(text) * 14 + 50
        sc.over += [f'<rect x="{lx-w/2:.0f}" y="{ly-14:.0f}" width="{w:.0f}" height="40" rx="20" fill="{col}" stroke="#FFFFFF" stroke-width="3"/>',
                    f'<text x="{lx:.0f}" y="{ly+13:.0f}" text-anchor="middle" font-family="{FONT_H}" font-size="19" fill="#FFFFFF">{text}</text>']

def stepline(sc, xs, y, stage=len, done_upto=1, col_done=SKY, col_new=ORG, solid_new=False):
    """Progress line 1 -> 2 -> 3 under the scene. stage = how many badges visible."""
    n = len(xs) if stage is len else stage
    for i in range(1, n):
        c = col_done if i <= done_upto else col_new
        sc.over.append(f'<line x1="{xs[i-1]}" y1="{y}" x2="{xs[i]-(18 if c == col_new else 0)}" y2="{y}" stroke="{c}" stroke-width="{5 if c == col_done else 7}" stroke-linecap="round"{"" if (c == col_done or solid_new) else " stroke-dasharray=\"18 10\""}/>')
        if c == col_new: sc.over.append(f'<polygon points="{xs[i]-2},{y} {xs[i]-26},{y-16} {xs[i]-26},{y+16}" fill="{c}"/>')
    for i in range(n):
        c = col_new if i > done_upto else col_done
        sc.over += [f'<circle cx="{xs[i]}" cy="{y}" r="22" fill="{NAVY}" stroke="{c}" stroke-width="4"/>', f'<text x="{xs[i]}" y="{y+8}" text-anchor="middle" font-family="{FONT_H}" font-size="20" fill="#FFFFFF">{i+1}</text>']

# ======================================================================= render
def count_shapes(svg): return len(re.findall(r"<(path|rect|circle|ellipse|polygon|line|polyline)\b", svg))

def png(svg, path, width=2400):
    import cairosvg; cairosvg.svg2png(bytestring=svg.encode(), write_to=path, output_width=width)

def preview(svg, path, bg=(255, 255, 255), width=1600, crop=None):
    """Flatten onto a slide colour to eyeball overlaps (white AND navy (21,50,91))."""
    import cairosvg; from PIL import Image
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=width))).convert("RGBA")
    base = Image.new("RGBA", im.size, (*bg, 255)); base.alpha_composite(im); base = base.convert("RGB")
    (base.crop(crop) if crop else base).save(path)

def animate(frames, gif=None, mp4=None, width=2400, matte=(255, 255, 255), last_hold=2500):
    """frames: list of (svg, ms). GIF = transparent (edges matted to `matte`, shared palette). MP4 = on matte, sharp + small."""
    import cairosvg, numpy as np; from PIL import Image
    imgs = [Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=width))).convert("RGBA") for s, _ in frames]
    durs = [d for _, d in frames]; durs[-1] = last_hold
    def flat(im):
        b = Image.new("RGBA", im.size, (*matte, 255)); b.alpha_composite(im); return b.convert("RGB"), np.array(im)[:, :, 3] < 128
    if gif:
        idx = sorted({0, len(imgs) // 3, 2 * len(imgs) // 3, len(imgs) - 1})
        sheet = Image.new("RGB", (imgs[0].width, imgs[0].height * len(idx)))
        for k, i in enumerate(idx): sheet.paste(flat(imgs[i])[0], (0, imgs[0].height * k))
        P = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT); pal = P.getpalette()[:765] + [0, 0, 0]; out = []
        for im in imgs:
            rgb, tr = flat(im); a = np.array(rgb.quantize(palette=P, dither=Image.Dither.NONE)); a[tr] = 255
            q = Image.fromarray(a, "P"); q.putpalette(pal); out.append(q)
        out[0].save(gif, save_all=True, append_images=out[1:], duration=durs, loop=0, transparency=255, disposal=2)
    if mp4:
        tmp = mp4 + "_frames"; os.makedirs(tmp, exist_ok=True); k = 0
        for im, d in zip(imgs, durs):
            rgb, _ = flat(im)
            for _ in range(max(1, round(d / 50))): rgb.save(f"{tmp}/{k:05d}.png"); k += 1
        h = imgs[0].height - imgs[0].height % 2
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "20", "-i", f"{tmp}/%05d.png", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-vf", f"scale={width}:{h}", mp4], check=True)
        import shutil; shutil.rmtree(tmp)
