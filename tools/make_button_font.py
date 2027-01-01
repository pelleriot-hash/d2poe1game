"""Cuts the letters of the button font out of WB's drawing of them: assets/fonts/carved.fnt and carved.png.

    python3 tools/make_button_font.py art_sources/fonts/button_font.png      needs numpy, scipy and Pillow

The drawing has the capitals in two rows, then the small letters in two, then the digits and the signs.
Each letter gets a thin dark outline, so that it stands out from the stone.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
src = Image.open(sys.argv[1]).convert('RGB')
W, H = src.size
a = np.array(src, float)
lum = a @ [0.35, 0.45, 0.2]
k = W / 1207.0
mask = lum > 58
lab, n = ndimage.label(mask)
sizes = ndimage.sum(mask, lab, range(1, n + 1))
mask = np.isin(lab, 1 + np.nonzero(sizes > 6 * k * k)[0])
mask = ndimage.binary_closing(mask, iterations=int(round(2 * k)))
rows = [('ABCDEFGHIJKLM', 10, 100), ('NOPQRSTUVWXYZ', 108, 196), ('abcdefghijklm', 212, 304),
        ('nopqrstuvwxyz', 306, 372), ('0123456789', 392, 470), (None, 484, 558)]
punct = ['.', ',', ';', ':', '!', '?', '’', "'", '“', '”', '(', ')', '[', ']', '{', '}', '/', '\\', '-', '_', '+', '=', '*', '%', '&', '@', '#']
glyphs = {}
for chars, top, bottom in rows:
    top, bottom = int(top * k), int(bottom * k)
    cols = mask[top:bottom].any(0)
    runs = []
    for x in np.nonzero(cols)[0]:
        if runs and x - runs[-1][1] <= 3 * k:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    names = list(chars) if chars else punct
    if chars:
        runs = [r for r in runs if r[1] - r[0] > 6 * k]
    if not chars and len(runs) == len(names) + 1:
        runs[8:10] = [[runs[8][0], runs[9][1]]]        # the two marks of one quote
    assert len(runs) == len(names), '%d letters found where there should be %d' % (len(runs), len(names))
    boxes = []
    for x0, x1 in runs:
        ys = np.nonzero(mask[top:bottom, x0:x1 + 1].any(1))[0]
        boxes.append((x0, top + ys[0], x1 + 1, top + ys[-1] + 1))
    base = np.median([b[3] for b in boxes]) if chars else None
    if chars == 'abcdefghijklm' or chars == 'nopqrstuvwxyz':
        base = np.median([b[3] for c, b in zip(names, boxes) if c not in 'gjpqy'])
    if not chars:
        base = boxes[names.index('!')][3]
    for c, b in zip(names, boxes):
        glyphs[c] = (b, base)
# the colon in the drawing looks like a semicolon, so it is made of two full stops
cap = np.median([glyphs[c][1] - glyphs[c][0][1] for c in 'EFHIKLTZ'])
digit = np.median([glyphs[c][1] - glyphs[c][0][1] for c in '0123456789'])
f = 34.0 / cap                  # shrunk to about the size it is shown at, so that it stays smooth
size = int(round(34 / 0.70))
# see-through around the letters, which keep their carved shading
soft = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8 * k)), float) / 255
soft = np.clip((soft - 0.2) / 0.6, 0, 1)
rgb = np.clip(a * 1.3 + 12, 0, 255)
pad = int(4 * k)
EDGE = 3                        # width of the dark outline, which shows about a pixel wide on a button
sheet = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
px, py, row = pad, pad, 0
lines = []
base_line = int(round(size * 1.02))
for c, ((x0, y0, x1, y1), base) in glyphs.items():
    # the digits are drawn small, and should stand as tall as the capitals
    f = 34.0 / (digit if c.isdigit() else cap)
    if c == '%':
        f = 34.0 / (y1 - y0)
    part = np.dstack([rgb[y0:y1, x0:x1], soft[y0:y1, x0:x1] * 255]).astype(np.uint8)
    if c == ':':
        x0, y0, x1, y1 = glyphs['.'][0]
        dot = np.dstack([rgb[y0:y1, x0:x1], soft[y0:y1, x0:x1] * 255]).astype(np.uint8)
        y0 = base - int(round(cap * 0.62))
        part = np.zeros((base - y0, x1 - x0, 4), np.uint8)
        part[:len(dot)] = dot
        part[-len(dot):] = dot
        y1 = base
    w, h = max(1, round((x1 - x0) * f)), max(1, round((y1 - y0) * f))
    part = Image.fromarray(part).resize((w, h), Image.LANCZOS)
    w, h = w + 2 * EDGE, h + 2 * EDGE
    letter = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    letter.paste(part, (EDGE, EDGE))
    yy, xx = np.mgrid[-EDGE:EDGE + 1, -EDGE:EDGE + 1]
    wide = ndimage.grey_dilation(np.array(letter)[:, :, 3], footprint=xx * xx + yy * yy <= EDGE * EDGE + 1)
    edge = Image.new('RGBA', (w, h), (12, 9, 8, 0))
    edge.putalpha(Image.fromarray(wide).filter(ImageFilter.GaussianBlur(0.6)))
    part = np.array(Image.alpha_composite(edge, letter))
    if px + w + pad > sheet.width:
        px, py, row = pad, py + row + pad, 0
    sheet.paste(Image.fromarray(part), (px, py))
    yoff = int(round(base_line - (base - y0) * f)) - EDGE
    lines.append('char id=%d x=%d y=%d width=%d height=%d xoffset=%d yoffset=%d xadvance=%d page=0 chnl=15' %
                 (ord(c), px, py, w, h, -EDGE, yoff, w - 2 * EDGE + round(size * 0.06)))
    px += w + pad
    row = max(row, h)
lines.append('char id=32 x=0 y=0 width=0 height=0 xoffset=0 yoffset=0 xadvance=%d page=0 chnl=15' % round(size * 0.32))
sheet.save('assets/fonts/carved.png', optimize=True)
open('assets/fonts/carved.fnt', 'w').write(
    'info face="Carved" size=%d bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing=1,1\n'
    'common lineHeight=%d base=%d scaleW=%d scaleH=%d pages=1 packed=0\npage id=0 file="carved.png"\nchars count=%d\n%s\n'
    % (size, round(size * 1.34), base_line, sheet.width, sheet.height, len(lines), '\n'.join(lines)))
