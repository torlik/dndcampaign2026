"""Print the player map as whole-room cut-outs on A4 sheets, 12.7 mm (half inch) per square.
Usage: python tools/split_map_pdf.py maps/goblin-prison.map maps/goblin-prison.player-print.pdf
Each piece is a room plus its wall and door squares (neighbouring pieces overlap on doors). Cut along the dashed lines."""
import sys, os, io
sys.path.insert(0, os.path.dirname(__file__))
import render_map as rm
from reportlab.lib.pagesizes import A4, landscape, portrait
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

src, out = sys.argv[1], sys.argv[2]
rm.OUT_S = rm.U
img = rm.render(src, True)
S = rm.U
SQ = 12.7 * mm
M = 8 * mm
GAP = 6 * mm
pdfmetrics.registerFont(TTFont("G", "C:/Windows/Fonts/georgia.ttf"))

# piece: (label, c0, r0, c1, r1) inclusive square ranges, floor plus one square of wall/door around it
# sheet: (orientation, [columns]); each column is a list of pieces stacked top to bottom
SHEETS = [
    ("portrait", [
        [("Room 4: Cell-block hall", 7, 1, 11, 19)],
        [("Room 3: Skeleton cell", 0, 1, 7, 7), ("Room 2: Pip's cell", 0, 7, 7, 13), ("Room 1: Starting cell", 0, 13, 7, 19)],
    ]),
    ("landscape", [
        [("Room 5: Guard room", 11, 8, 20, 16), ("Room 8: Cistern", 2, 19, 11, 23)],
        [("Room 6: Shaman's den", 11, 2, 20, 8), ("Room 7: Larder and kitchen", 11, 16, 20, 22)],
    ]),
    ("landscape", [
        [("Room 9: Chief's den", 21, 6, 34, 18)],
        [("Room 10: Cave mouth", 34, 4, 39, 13)],
    ]),
]

c = canvas.Canvas(out, pagesize=A4)
c.setTitle("Goblin Holding Pen - player map")
for n, (orient, columns) in enumerate(SHEETS, 1):
    W, H = (portrait if orient == "portrait" else landscape)(A4)
    c.setPageSize((W, H))
    x = M
    for col in columns:
        colw = max((p[3] - p[1] + 1) * SQ for p in col)
        y = H - M
        for label, c0, r0, c1, r1 in col:
            w, h = (c1 - c0 + 1) * SQ, (r1 - r0 + 1) * SQ
            tile = img.crop((c0 * S, rm.TOP + r0 * S, (c1 + 1) * S, rm.TOP + (r1 + 1) * S))
            buf = io.BytesIO(); tile.save(buf, "PNG"); buf.seek(0)
            c.drawImage(ImageReader(buf), x, y - h, w, h)
            c.setStrokeGray(0.35); c.setLineWidth(0.5); c.setDash(2.5, 2.5)
            c.rect(x, y - h, w, h)
            c.setDash(); c.setFont("G", 7); c.setFillGray(0.35)
            c.drawString(x, y - h - 4.2 * mm, label)
            y -= h + GAP
        x += colw + GAP + 4 * mm
    c.setFont("G", 7); c.setFillGray(0.35)
    c.drawRightString(W - M, 3 * mm, f"Goblin Holding Pen, sheet {n} of {len(SHEETS)}. 1 square = 5 ft. Cut along the dashed lines.")
    c.showPage()
c.save()
