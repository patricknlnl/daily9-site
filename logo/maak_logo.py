"""Draws the daily9.am logo as pure vector SVG (no fonts needed).
Run: python maak_logo.py  -> writes the SVG files next to this script."""
from pathlib import Path

HIER = Path(__file__).parent
KLEUREN = {
    "groen": ("#123a2c", "#ff7a1a"),   # house style: dark green + orange
    "blauw": ("#0f2648", "#ec6340"),   # as in the downloaded draft
}


def ring(cx, cy, r, w, c):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c}" stroke-width="{w}"/>'


def rect(x1, y1, x2, y2, c):
    return f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" fill="{c}"/>'


def negen(donker, oranje, dx=0, dy=0):
    """The 9 as a clock face showing 9:00 (hour hand left, minute hand up)."""
    cx, cy = 1391 + dx, 887 + dy
    staart = " ".join(f"{x + dx},{y + dy}" for x, y in
                      [(1455, 1020), (1310, 1221), (1392, 1221), (1548, 990), (1530, 960)])
    return (ring(cx, cy, 145, 66, donker)
            + f'<polygon points="{staart}" fill="{donker}"/>'
            + f'<line x1="{cx}" y1="{cy}" x2="{cx - 68}" y2="{cy}" stroke="{oranje}" stroke-width="26" stroke-linecap="round"/>'
            + f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - 86}" stroke="{oranje}" stroke-width="18" stroke-linecap="round"/>'
            + f'<circle cx="{cx}" cy="{cy}" r="17" fill="{oranje}"/>')


def woordmerk(donker, oranje):
    d = donker
    o = oranje
    delen = [
        ring(360, 971, 88, 60, d), rect(418, 770, 480, 1085, d),               # d
        ring(626, 971, 88, 60, o), rect(684, 858, 745, 1085, o),               # a
        rect(781, 858, 843, 1085, o), f'<circle cx="812" cy="798" r="37" fill="{o}"/>',  # i
        rect(879, 770, 941, 1085, d),                                          # l
        f'<polygon points="956,858 1023,858 1077,1003 1130,858 1196,858 1077,1162 1012,1162 1044,1080" fill="{d}"/>',  # y
        negen(d, o),
        '<g transform="translate(1530,1085) scale(1.9) translate(-1487,-1168)">',  # .am, larger, on the main baseline
        f'<circle cx="1487" cy="1160" r="13" fill="{d}"/>',                    # .
        ring(1538, 1137, 23, 16, d), rect(1561, 1103, 1577, 1168, d),           # a
        f'<path d="M1597,1168 V1103 M1597,1133 a24,24 0 0 1 48,0 V1168 M1645,1133 a24,24 0 0 1 48,0 V1168" '
        f'fill="none" stroke="{d}" stroke-width="16"/>',                       # m
        '</g>',
    ]
    return delen


def svg(inhoud, vb, bg=None):
    achter = f'<rect x="{vb[0]}" y="{vb[1]}" width="{vb[2]}" height="{vb[3]}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(str, vb))}">'
            + achter + "".join(inhoud) + "</svg>\n")


for naam, (donker, oranje) in KLEUREN.items():
    w = woordmerk(donker, oranje)
    (HIER / f"daily9-{naam}.svg").write_text(svg(w, (200, 690, 1770, 590)), encoding="utf-8")
    # light version for dark backgrounds
    (HIER / f"daily9-{naam}-licht.svg").write_text(
        svg(woordmerk("#f6efe1", oranje), (200, 690, 1770, 590), bg=donker), encoding="utf-8")
    # square mark for avatars and favicon: the 9-clock on the dark colour
    (HIER / f"icoon-{naam}.svg").write_text(
        svg([negen("#f6efe1", oranje, dx=-1391, dy=-887)], (-310, -232, 620, 620), bg=donker),
        encoding="utf-8")
# light, transparent version for the site header and footer (house green)
(HIER / "daily9-licht.svg").write_text(
    svg(woordmerk("#f6efe1", KLEUREN["groen"][1]), (200, 690, 1770, 590)), encoding="utf-8")
print("klaar")
