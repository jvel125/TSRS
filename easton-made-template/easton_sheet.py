"""Easton Made standard shop drawing sheet, 11 x 17 in landscape. Sheet units are mm.

    from easton_sheet import new_sheet
    fig, ax = new_sheet(title='...', subtitle='...', number='EM-001', ...)
    # draw inside AREA, then fig.savefig('drawing.pdf')

Run this file to rebuild the blank template: a fillable PDF and a PNG background."""
import json, os
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, PathPatch
from matplotlib.path import Path
HERE = os.path.dirname(os.path.abspath(__file__))
GREEN, WHITE, YELLOW, ASPHALT, GRAY = '#1F5C3F', '#F7F5EF', '#E8B23A', '#2B2D2F', '#B8B9B4'
SW, SH, M = 431.8, 279.4, 8.0
STRIP = 30.0                                       # title strip height
AREA = (M + 4, M + STRIP + 4, SW - M - 4, SH - M - 4)     # x0, y0, x1, y1 free for drawing
REG, BOLD, BLACK = [fm.FontProperties(fname=f'{HERE}/fonts/Overpass-{w}.ttf') for w in (400, 700, 900)]
plt.rcParams['pdf.fonttype'] = 42

LX, TX = M + 62, 200.0                             # logo panel edge, title cell edge
R = SW - M
c = np.linspace(TX, R, 5)
# key: (label, x, y, w, h)
CELLS = {
    'title':    (None, LX, M + 12, TX - LX, 18),
    'subtitle': ('DESCRIPTION', LX, M, TX - LX, 12),
    'number':   ('DRAWING NO.', c[0], M + 20, c[1]-c[0], 10), 'rev':   ('REV', c[1], M + 20, c[2]-c[1], 10),
    'date':     ('DATE', c[2], M + 20, c[3]-c[2], 10),        'sheet': ('SHEET', c[3], M + 20, c[4]-c[3], 10),
    'size':     ('OVERALL SIZE', c[0], M + 10, c[1]-c[0], 10), 'scale': ('SCALE', c[1], M + 10, c[2]-c[1], 10),
    'material': ('MATERIAL', c[2], M + 10, c[3]-c[2], 10),    'printer': ('PRINTER', c[3], M + 10, c[4]-c[3], 10),
    'file':     ('PRINT FILE', c[0], M, c[2]-c[0], 10),       'drawn': ('DRAWN BY', c[2], M, c[3]-c[2], 10),
    'checked':  ('CHECKED BY', c[3], M, c[4]-c[3], 10),
}
SIZES = {'title': 16, 'subtitle': 9}
RX, RY, RW, RH = (318.0, 330.0, 404.0, R), M + STRIP, None, 5.6     # revision block columns, bottom, -, row height
REV_ROWS = 3

def _path(rings, tf):
    vs, cd = [], []
    for r in rings:
        q = np.array([tf(*p) for p in r]); vs.append(q); cd += [1] + [2] * (len(q) - 2) + [79]
    return Path(np.vstack(vs), cd)

def logo(ax, cx, cy, width):
    """Easton Made sign logo, traced from the 3D print plaque (120 mm wide)."""
    d = json.load(open(f'{HERE}/logo_outline.json')); k = width / 120.0
    tf = lambda x, y: (cx + x * k, cy + y * k)
    rings = sorted(d['base_green'], key=lambda r: -np.ptp(np.array(r)[:, 0]))
    ax.add_patch(PathPatch(_path(rings[:1], tf), fc=GREEN, ec='none', zorder=5))
    ax.add_patch(PathPatch(_path(d['relief_white'], tf), fc=WHITE, ec='none', zorder=6))
    for r in rings[1:] + d['relief_gold']:
        ax.add_patch(PathPatch(_path([r], tf), fc=YELLOW, ec='none', zorder=6))

def new_sheet(revisions=(), **v):
    """revisions: up to 3 tuples (rev, description, date), oldest first."""
    fig = plt.figure(figsize=(17, 11)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, SW); ax.set_ylim(0, SH); ax.axis('off'); ax.set_autoscale_on(False)
    box = lambda x, y, w, h, **k: ax.add_patch(Rectangle((x, y), w, h, **{'fc': 'none', 'ec': ASPHALT, 'lw': .7, **k}))
    def t(x, y, s, z, f=REG, col=ASPHALT, **k):
        return ax.text(x, y, s, fontproperties=f.copy(), color=col, **{'va': 'baseline', 'size': z, **k})
    # title strip
    box(M, M, LX - M, STRIP, fc=WHITE, ec='none'); logo(ax, (M + LX) / 2, M + STRIP / 2, 50)
    box(LX, M + 12, TX - LX, 18, fc=GREEN, ec='none')
    for k, (lab, x, y, w, h) in CELLS.items():
        if k != 'title': box(x, y, w, h)
        if lab: t(x + 1.8, y + h - 3, lab, 5.2, BOLD, '#5A5E61')
        s = v.get(k, '')
        if s:
            a = t(x + (4 if k == 'title' else 1.8), y + (6.6 if k == 'title' else 2.2), s, SIZES.get(k, 8),
                  BLACK if k == 'title' else BOLD, WHITE if k == 'title' else ASPHALT)
            fig.canvas.draw(); wd = a.get_window_extent().width / fig.bbox.width * SW
            lim = w - (8 if k == 'title' else 3.4)
            if wd > lim: a.set_fontsize(a.get_fontsize() * lim / wd)       # shrink to fit its cell
    # revision block
    for i in range(REV_ROWS + 1):
        y = RY + (REV_ROWS - i) * RH
        for j in range(3): box(RX[j], y, RX[j+1] - RX[j], RH, fc=WHITE if i == 0 else 'white', lw=.5)
        row = ('REV', 'REVISION', 'DATE') if i == 0 else (revisions[i-1] if i <= len(revisions) else ('', '', ''))
        for j, s in enumerate(row): t(RX[j] + 1.6, y + 1.8, s, 5.4 if i == 0 else 6.6, BOLD if i == 0 else REG)
    # frame: yellow road stripe over the strip, green border
    ax.add_patch(Rectangle((M, M + STRIP - .1), RX[0] - M, 1.1, fc=YELLOW, ec='none', zorder=7))
    box(M, M, SW - 2*M, SH - 2*M, ec=GREEN, lw=2.6, zorder=8)
    return fig, ax

def _fillable(src, dst):
    import io
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor, Color
    from pypdf import PdfReader, PdfWriter
    mm = 72 / 25.4; buf = io.BytesIO(); cv = canvas.Canvas(buf, pagesize=(1224, 792)); f = cv.acroForm
    clear = Color(1, 1, 1, alpha=0)
    def fld(n, tip, x, y, w, h, z, col=ASPHALT, font='Helvetica-Bold'):
        f.textfield(name=n, tooltip=tip, x=x*mm, y=y*mm, width=w*mm, height=h*mm, fontSize=z, fontName=font,
                    textColor=HexColor(col), fillColor=clear, borderColor=clear, borderWidth=0, forceBorder=False)
    for k, (lab, x, y, w, h) in CELLS.items():
        if k == 'title': fld(k, 'Title', x + 3, y + 3.5, w - 6, 11, 16, WHITE)
        else: fld(k, lab.title(), x + .8, y + .6, w - 1.6, h - 4.2, 8)
    for i in range(1, REV_ROWS + 1):
        for j, n in enumerate(('rev', 'description', 'date')):
            fld(f'revision{i}_{n}', f'Revision {i} {n}', RX[j] + .6, RY + (REV_ROWS - i) * RH + .5, RX[j+1] - RX[j] - 1.2, RH - 1, 6.5, font='Helvetica')
    cv.showPage(); cv.save(); buf.seek(0)
    w = PdfWriter(clone_from=PdfReader(buf)); w.pages[0].merge_page(PdfReader(src).pages[0], over=False)
    w.write(dst)

if __name__ == '__main__':
    fig, ax = new_sheet(); out = f'{HERE}/easton_made_shop_drawing_template'
    fig.savefig('/tmp/_em_blank.pdf'); fig.savefig(out + '_background.png', dpi=200)
    _fillable('/tmp/_em_blank.pdf', out + '.pdf'); os.remove('/tmp/_em_blank.pdf')
