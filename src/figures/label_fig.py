"""Make the labelled 3D glacier figure for the PDF and Word proposal.
Usage: python3 label_fig.py twin_3d_unlabelled.png gangotri_3d_labelled.png
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg.convert("RGB")
d = ImageDraw.Draw(im)
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts") + os.sep
fb = ImageFont.truetype(F + "Tinos-Bold.ttf", 38)
fr = ImageFont.truetype(F + "Tinos-Regular.ttf", 28)
NAVY, TEAL = (31, 58, 95), (29, 111, 122)
def label(pt, anchor_xy, title, sub, align="left"):
    x, y = anchor_xy
    for w, col in ((9, "white"), (3, NAVY)):
        d.line([anchor_xy, pt], fill=col, width=w)
    r = 11
    d.ellipse([pt[0]-r-3, pt[1]-r-3, pt[0]+r+3, pt[1]+r+3], fill="white")
    d.ellipse([pt[0]-r, pt[1]-r, pt[0]+r, pt[1]+r], fill=TEAL)
    a = "ls" if align == "left" else "rs"
    d.text((x + (12 if align == "left" else -12), y - 6), title, font=fb, fill=NAVY, anchor=a)
    d.text((x + (12 if align == "left" else -12), y + 30), sub, font=fr, fill=(60, 60, 60), anchor=a)
label((716, 126), (900, 60), "Gaumukh", "snout of Gangotri Glacier, source of the Bhagirathi")
label((621, 409), (400, 52), "Gangotri Glacier", "main glacier trunk", align="right")
im.save(out, optimize=True)
print(im.size)
