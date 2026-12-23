"""Draw icon options (1024px, downscaled for quality). python make_icons.py -> opt-*.png + preview.png"""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 1024
NAVY, WHITE = "#16202c", "#ffffff"
DIRC = ["#148a3a", "#0b8f9c", "#7a4a1d", "#e07800", "#d92323", "#b0278f", "#1565d8", "#6a3fc4"]


def base(bg):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=200, fill=bg)
    return im, d


def arrow(d, cx, cy, size, angle, fill, outline=None, ow=0):
    # Arrow pointing up (angle 0), rotated clockwise by angle degrees.
    pts = [(0, -1), (0.62, -0.05), (0.24, -0.05), (0.24, 1), (-0.24, 1), (-0.24, -0.05), (-0.62, -0.05)]
    a = math.radians(angle)
    P = [(cx + size * (x * math.cos(a) - y * math.sin(a)), cy + size * (x * math.sin(a) + y * math.cos(a))) for x, y in pts]
    d.polygon(P, fill=fill, outline=outline, width=ow)


def opt_a():
    """Road in perspective with a big direction arrow."""
    im, d = base(NAVY)
    d.polygon([(330, 1023), (694, 1023), (560, 170), (464, 170)], fill="#3b4756")
    for y0 in range(230, 1000, 150):
        t0, t1 = (y0 - 170) / 853, (y0 + 70 - 170) / 853
        w0, w1 = 6 + 14 * t0, 6 + 14 * t1
        d.polygon([(512 - w0, y0), (512 + w0, y0), (512 + w1, y0 + 70), (512 - w1, y0 + 70)], fill="#e8eef5")
    arrow(d, 512, 560, 300, 0, "#148a3a", WHITE, 22)
    return im


def opt_b():
    """Report sheet with lines + compass arrow badge."""
    im, d = base("#1565d8")
    d.rounded_rectangle([210, 150, 760, 880], radius=60, fill=WHITE)
    for i, y in enumerate(range(300, 720, 95)):
        d.rounded_rectangle([300, y, 670 - (120 if i % 2 else 0), y + 34], radius=17, fill="#c9d4e2")
    d.ellipse([560, 560, 900, 900], fill=WHITE)
    d.ellipse([585, 585, 875, 875], fill="#d92323")
    arrow(d, 730, 730, 115, 45, WHITE)
    return im


def opt_c():
    """Israeli-style blue one-way sign: white arrow on blue."""
    im, d = base("#0d4fae")
    d.rounded_rectangle([110, 330, 914, 694], radius=60, fill=WHITE)
    d.rounded_rectangle([140, 360, 884, 664], radius=40, fill="#1565d8")
    arrow(d, 512, 512, 330, 90, WHITE)
    return im


def opt_d():
    """8-color compass rose (the map's legend) with a white needle."""
    im, d = base(NAVY)
    c, r = 512, 400
    for i in range(8):
        d.pieslice([c - r, c - r, c + r, c + r], i * 45 - 22.5 - 90, i * 45 + 22.5 - 90, fill=DIRC[i], outline=NAVY, width=14)
    d.ellipse([c - 150, c - 150, c + 150, c + 150], fill=NAVY)
    arrow(d, c, c, 250, 0, WHITE)
    return im


OPTS = {"A": ("כביש וחץ", opt_a), "B": ("דוח ומצפן", opt_b), "C": ("תמרור חד סטרי", opt_c), "D": ("שושנת הרוחות", opt_d)}

if __name__ == "__main__":
    font = None
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            font = ImageFont.truetype(f, 30); big = ImageFont.truetype(f, 44); break
        except OSError:
            pass
    sheet = Image.new("RGB", (4 * 300 + 40, 520), "#e9edf2")
    sd = ImageDraw.Draw(sheet)
    for i, (k, (label, fn)) in enumerate(OPTS.items()):
        im = fn()
        im.save(f"opt-{k}.png")
        x = 20 + i * 300
        sheet.paste(im.resize((240, 240), Image.LANCZOS), (x + 30, 30), im.resize((240, 240), Image.LANCZOS))
        # home-screen size on a dark wallpaper
        sd.rounded_rectangle([x + 60, 300, x + 240, 470], radius=20, fill="#2b3442")
        small = im.resize((110, 110), Image.LANCZOS)
        sheet.paste(small, (x + 95, 320), small)
        sd.text((x + 150, 285), k, fill="#16202c", font=big, anchor="ms")
        sd.text((x + 150, 455), label[::-1], fill="white", font=font, anchor="ms")  # PIL has no bidi: reverse Hebrew
    sheet.save("preview.png")
    print("ok")
