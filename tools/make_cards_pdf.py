"""Build 'Session 1 Memory Cards.pdf' (A4, 8 cut-out cards).
Left: memory card from 'Session 1 Memory Cards.txt'. Right: cave exit flashback beat from 'Session 1 Read Aloud.txt'.
Usage: make_cards_pdf.py <memory cards txt> <read aloud txt> <out pdf>"""
import re, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

src, flash, out = sys.argv[1], sys.argv[2], sys.argv[3]
pdfmetrics.registerFont(TTFont("G", "C:/Windows/Fonts/georgia.ttf"))
pdfmetrics.registerFont(TTFont("GB", "C:/Windows/Fonts/georgiab.ttf"))

text = open(src, encoding="utf-8").read()
memory = {m.group(1): m.group(2).strip() for m in
          re.finditer(r"={10,}\n([A-Z]+)\n={10,}\n\n(.*?)(?=\n={10,}|\Z)", text, re.S)}
beats = {m.group(1): m.group(2).strip() for m in
         re.finditer(r"^(CASSIAN|EMILY|THORGAR|BILLY): (.*)$", open(flash, encoding="utf-8").read(), re.M)}
order = ["CASSIAN", "EMILY", "THORGAR", "BILLY"]

W, H = A4
cw, ch = W / 2, H / 4
c = canvas.Canvas(out, pagesize=A4)
c.setTitle("Session 1 Memory Cards")

def card(x, y, name, body):
    pad = 9 * mm
    c.setFont("GB", 12); c.drawString(x + pad, y + ch - 12 * mm, name.capitalize())
    size = 10
    while True:
        lines = simpleSplit(body, "G", size, cw - 2 * pad)
        if len(lines) * size * 1.35 <= ch - 24 * mm: break
        size -= 0.25
    c.setFont("G", size)
    ty = y + ch - 20 * mm
    for ln in lines:
        c.drawString(x + pad, ty, ln); ty -= size * 1.35

for r, n in enumerate(order):
    y = H - (r + 1) * ch
    card(0, y, n, memory[n])
    card(cw, y, n, beats[n][0].upper() + beats[n][1:])

c.setStrokeGray(0.6); c.setDash(3, 3); c.setLineWidth(0.5)
c.line(cw, 0, cw, H)
for i in range(1, 4): c.line(0, i * ch, W, i * ch)
c.save()
