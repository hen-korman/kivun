"""Second round of icon ideas (E-H) + a preview sheet of all eight."""
import math
from PIL import Image, ImageDraw, ImageFont
from make_icons import S, NAVY, WHITE, DIRC, base, arrow, OPTS

HEB_FONT = "C:/Windows/Fonts/arialbd.ttf"


def opt_e():
    """Map pin with a direction arrow inside, on a light street grid."""
    im, d = base("#eef1f5")
    for x in (180, 470, 780):
        d.rectangle([x, 0, x + 60, S], fill=WHITE)
    for y in (230, 620):
        d.rectangle([0, y, S, y + 60], fill=WHITE)
    d.rectangle([470, 0, 530, S], fill="#148a3a")
    d.rectangle([0, 620, S, 680], fill="#1565d8")
    # pin
    cx, cy, r = 512, 430, 250
    d.polygon([(cx - 205, cy + 140), (cx + 205, cy + 140), (cx, cy + 470)], fill="#d92323")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#d92323")
    d.ellipse([cx - 165, cy - 165, cx + 165, cy + 165], fill=WHITE)
    arrow(d, cx, cy, 120, 0, "#d92323")
    return im


def opt_f():
    """Top view of an intersection: green up and red down on one street, blue left on the other."""
    im, d = base("#2b3442")
    d.rectangle([382, 0, 642, S], fill="#4a5666")
    d.rectangle([0, 382, S, 642], fill="#4a5666")
    for y in list(range(20, 360, 90)) + list(range(670, 1010, 90)):
        d.rectangle([505, y, 519, y + 50], fill="#e8eef5")
    for x in list(range(20, 360, 90)) + list(range(670, 1010, 90)):
        d.rectangle([x, 505, x + 50, 519], fill="#e8eef5")
    arrow(d, 448, 220, 120, 0, "#148a3a", WHITE, 10)
    arrow(d, 576, 800, 120, 180, "#d92323", WHITE, 10)
    arrow(d, 800, 448, 120, 270, "#1565d8", WHITE, 10)
    return im


def opt_g():
    """Classic compass needle (red north half) with the Hebrew north letter."""
    im, d = base(NAVY)
    c = 512
    d.ellipse([112, 112, 912, 912], outline="#3b4756", width=26)
    for i in range(8):
        a = math.radians(i * 45)
        r0, r1 = (330, 380) if i % 2 else (300, 380)
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))], fill="#8794a6", width=16)
    d.polygon([(c, 180), (c + 95, c), (c - 95, c)], fill="#d92323")
    d.polygon([(c, 844), (c + 95, c), (c - 95, c)], fill=WHITE)
    d.ellipse([c - 36, c - 36, c + 36, c + 36], fill=NAVY)
    return im


def opt_h():
    """The word כיוון with an arrow under it."""
    im, d = base("#1565d8")
    f = ImageFont.truetype(HEB_FONT, 300)
    d.text((512, 430), "כיוון"[::-1], font=f, fill=WHITE, anchor="mm")   # PIL has no bidi: reverse
    d.rounded_rectangle([200, 640, 720, 720], radius=40, fill="#ffd400")
    d.polygon([(700, 590), (860, 680), (700, 770)], fill="#ffd400")
    return im


MORE = {"E": ("סיכת מיקום", opt_e), "F": ("צומת", opt_f), "G": ("מחט מצפן", opt_g), "H": ("המילה כיוון", opt_h)}

if __name__ == "__main__":
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 28)
    big = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
    allopts = {**OPTS, **MORE}
    sheet = Image.new("RGB", (4 * 300 + 40, 2 * 330 + 20), "#e9edf2")
    sd = ImageDraw.Draw(sheet)
    for i, (k, (label, fn)) in enumerate(allopts.items()):
        im = fn()
        im.save(f"opt-{k}.png")
        x, y = 20 + (i % 4) * 300, 10 + (i // 4) * 330
        big_im = im.resize((200, 200), Image.LANCZOS)
        sheet.paste(big_im, (x + 10, y + 40), big_im)
        small = im.resize((80, 80), Image.LANCZOS)   # roughly home-screen size
        sheet.paste(small, (x + 200, y + 160), small)
        sd.text((x + 20, y + 5), k, fill="#16202c", font=big)
        sd.text((x + 140, y + 270), label[::-1], fill="#16202c", font=font, anchor="ma")
    sheet.save("preview.png")
    print("ok")
