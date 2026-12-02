"""Campus built in stages (0-7) - staged-build series pattern.
Each stage adds one visual layer; badge of the current stage is red, earlier ones navy."""
from iso import *

# name, x, y, w, d, h_now, h_target, colour, crown at result, badge stage
BUILDINGS = [
    ("orange",    6,  5, 11, 10, 10, 14, "orange",    "pyramid_teal", 2),
    ("blue",     21,  4, 13, 12, 22, 31, "blue",      "stepped",      7),
    ("lightblue",41,  6, 11, 10,  9, 12, "lightblue", "slab",         3),
    ("white",     4, 29, 11, 10,  7,  9, "white",     "pyramid",      None),
    ("peach",    32, 31, 11, 10,  8, 11, "peach",     "pyramid",      4),
]
PLINTH = (0, 0, 56, 48)
ROAD_Y = 21.5

def build(stage=7, numbers=True, W=2400, H=1750):
    sc = Scene(W, H)
    z = sc.zone(1130, 560, 20)
    x0, y0, w, d = PLINTH
    plinth(z, x0, y0, w, d, h=1.5, top="#DCE3EA", sides=("#9AA4AF", "#7D8792"), grid=0)
    fence(z, .4, .4, w - .8, d - .8, step=3.4, gaps=[("s", 16, 30), ("w", 20, 26), ("e", 20, 26)])
    # ground layer: parks always; plaza from stage 6 (before: plain paving)
    park(z, 15.5, 26.5, 12, 3.2); park(z, 15, 14.2, 5.5, 5.2); park(z, 35.5, 12.5, 5.5, 7); park(z, 44.5, 29, 9, 5)
    if stage >= 6: plaza(z, 16, 31, 14, 13)
    for t in frange(2.5, 53, 2.6):
        if not (19 <= t <= 26): tree(z, t, 1.7, 1.2)                    # back tree line along fence
    for t in frange(3, 46, 2.6):
        if not (18 <= t <= 28): tree(z, 1.7, t, 1.2)                    # left tree line
    for name, bx, by, bw, bd, *_ in BUILDINGS:                           # hedges in front of each building
        hedge(z, bx + .3, by + bd + .7, bw - .6); hedge(z, bx + bw + .7, by + .3, bd - .6, "y")
    for (bx_, by_, al) in ((17, 27.4, "x"), (23, 27.4, "x"), (46, 30, "x"), (37, 14, "y")): bench(z, bx_, by_, al)
    if stage >= 4:
        street(z, 2, ROAD_Y, 54, 3.6, "x", crossings=(11, 38))
        for cx, col in ((7, RED), (26, BLUE), (47, "#F2B705")): car(z, cx, ROAD_Y + (.4 if cx != 26 else 2.1), col)
    else:  # service path before the parenting road exists
        z.flat(2, ROAD_Y + 1, 54, 1.6, "#BCC4CE", z=.02, depth=-905)
    # buildings (+ stage overlays)
    for name, bx, by, bw, bd, h0, h1, col, crown, bstage in BUILDINGS:
        final = stage >= 7
        tower(z, bx, by, bw, bd, h1 if final else h0, col, lit=final, crown=crown if final else None)
        if 1 <= stage <= 6: envelope(z, bx, by, bw, bd, h0 + (.9 if stage < 7 else 0), h1 + 1.2)
        if 2 <= stage <= 6: steel_frame(z, bx, by, bw, bd, h0)
    # people (stage 3+): at building entrances
    if stage >= 3:
        rnd = random.Random(7)
        for name, bx, by, bw, bd, *_ in BUILDINGS:
            for i in range(4):
                person(z, bx + 1 + i * (bw - 2) / 3 + rnd.uniform(-.3, .3), by + bd + 1.3 + rnd.uniform(0, .8), 0, (RED, NAVY, BLUE)[i % 3], .85)
    if stage >= 5:
        for (lx, ly) in ((10, 20.6), (27, 20.6), (44, 20.6), (19, 33), (29, 42.5), (36, 26.2), (52, 26.2)): lamp(z, lx, ly)
    if stage >= 6: crowd(z, 16.8, 34, 10, 9.5, n=42, seed=5)
    # numbered badges
    if numbers and stage >= 1:
        def top_of(b, final):
            name, bx, by, bw, bd, h0, h1, col, crown, bs = b
            hh = (h1 + (9.5 if "pyramid" in crown else 6)) if final else (h1 + 1.2 if stage >= 1 else h0)
            return z.P(bx + bw / 2, by + bd / 2, hh)
        badge(sc, *[a + b for a, b in zip(z.P(0, d, 0), (0, -70))], 1, stage == 1)
        for b in BUILDINGS:
            if b[9] and stage >= b[9]:
                X, Y = top_of(b, stage >= 7); badge(sc, X, Y - 60, b[9], stage == b[9])
        if stage >= 5: X, Y = z.P(19, 33, 5); badge(sc, X - 10, Y - 40, 5, stage == 5)
        if stage >= 6: X, Y = z.P(21.5, 38.5, 3); badge(sc, X, Y - 45, 6, stage == 6)
    return sc

NAMES = ["0_Kawasan_berdiri", "1_Target_jangka_panjang", "2_Proses_bisnis_diperkuat", "3_Orang_tepat_dan_mampu",
         "4_Model_hubungan_induk_anak", "5_Tata_kelola_dan_enabler", "6_Budaya_bersama", "7_Hasil_target"]

if __name__ == "__main__":
    import sys
    only = [int(a) for a in sys.argv[1:]] or range(8)
    os.makedirs("out/PNG", exist_ok=True); os.makedirs("out/PNG_dengan_nomor", exist_ok=True); os.makedirs("out/SVG", exist_ok=True)
    for st in only:
        s0 = build(st, numbers=False).svg(); s1 = build(st, numbers=True).svg()
        open(f"out/SVG/{NAMES[st]}.svg", "w").write(s1)
        png(s0, f"out/PNG/{NAMES[st]}.png"); png(s1, f"out/PNG_dengan_nomor/{NAMES[st]}.png")
        preview(s1, f"out/prev_{st}.png", width=1200)
        print(st, NAMES[st], "shapes", count_shapes(s1))
