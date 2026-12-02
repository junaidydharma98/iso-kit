from iso import *
CAPS = [("DIGITAL & DATA", ["Organisasi berbasis data dan AI", "untuk keputusan yang lebih baik"], NAVY, "data"),
        ("HILIRISASI & KOMERSIAL", ["Dari sumber daya menuju produk", "bernilai tambah tinggi"], RED, "factory"),
        ("GEOLOGI", ["Pemahaman sumber daya yang lebih", "akurat untuk pertumbuhan"], PAL["brown"], "geology"),
        ("TAMBANG", ["Operasi yang aman, produktif,", "dan berkelanjutan"], ORG, "mining"),
        ("INOVASI", ["Solusi inovatif melalui kolaborasi", "dan ekosistem terbuka"], RED, "idea"),
        ("SDM & KEPEMIMPINAN", ["Talenta unggul yang", "menggerakkan transformasi"], NAVY, "people"),
        ("RISIKO & TATA KELOLA", ["Organisasi yang tangguh, transparan,", "dan patuh terhadap regulasi"], BLUE, "shield"),
        ("INVESTASI & PORTOFOLIO", ["Pertumbuhan disiplin dan berkelanjutan", "dengan strategi jangka panjang"], NAVY, "growth"),
        ("KEBERLANJUTAN (ESG)", ["Operasi bertanggung jawab dan", "menciptakan nilai jangka panjang"], GREEN, "esg")]
def build(labels=True):
    sc = Scene(2400, 1400); z = sc.zone(1200, 700, 13)
    pos = ring(len(CAPS))
    for (x, y, ang), (t, ls, col, kind) in zip(pos, CAPS):
        spoke(z, x, y, col); tile(z, x, y, col); icon(z, kind, x, y, col)
        worker(z, x + 3.4, y + 3.6)
    compass_hub(z)
    if labels:
        for (x, y, ang), (t, ls, col, kind) in zip(pos, CAPS):
            X, Y = z.P(x, y); slot = label_slot(ang)
            if slot == "above": card(sc, X, Y - 275, t, ls, col, (X, Y - 135), "above")
            elif slot == "below": card(sc, X, Y + 115, t, ls, col, (X, Y + 70), "below")
            else:
                ex, ey = z.P(x + (4.6 if slot == "right" else -4.6), y + (-4.6 if slot == "right" else 4.6))
                card(sc, ex + (210 if slot == "right" else -210), ey - 48, t, ls, col, (ex + (8 if slot == "right" else -8), ey - 6), slot)
    return sc
sc = build(); s = sc.svg(); print("shapes", count_shapes(s))
png(s, "hub.png"); preview(s, "hub_prev.png")
