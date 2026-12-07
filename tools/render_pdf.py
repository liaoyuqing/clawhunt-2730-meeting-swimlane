# -*- coding: utf-8 -*-
"""把 model.py 渲染成矢量 PDF（reportlab，内嵌中文字体子集，可复制文字）。"""
import os
import sys

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts as F  # noqa: E402
import model as M  # noqa: E402
import textwrap_cjk as TW  # noqa: E402

SCALE = 0.72  # 模型像素 -> PDF 点（输出约 1728 x 2639 pt）

INK = HexColor("#222222")
EDGE = HexColor("#5A5A5A")
GRAY = HexColor("#8A8A8A")

STYLE = {
    "task":    {"fill": "#DAE8FC", "line": "#6C8EBF", "radius": 10},
    "start":   {"fill": "#D5E8D4", "line": "#82B366", "radius": None},
    "end":     {"fill": "#F8CECC", "line": "#B85450", "radius": None},
    "gateway": {"fill": "#FFE6CC", "line": "#D79B00", "radius": None},
    "timer":   {"fill": "#E1D5E7", "line": "#9673A6", "radius": None},
}


def register_fonts():
    reg, ri, bold, bi = F.find()
    pdfmetrics.registerFont(TTFont("CJK", reg, subfontIndex=ri))
    if bold != reg or bi != ri:
        pdfmetrics.registerFont(TTFont("CJK-B", bold, subfontIndex=bi))
    else:
        pdfmetrics.registerFont(TTFont("CJK-B", reg, subfontIndex=ri))


class Painter:
    def __init__(self, c):
        self.c = c

    def y(self, v):
        return M.CANVAS_H - v

    def rect(self, x, top, w, h, fill=None, stroke=None, lw=1.4, radius=None):
        c = self.c
        c.setLineWidth(lw)
        if stroke:
            c.setStrokeColor(HexColor(stroke))
        if fill:
            c.setFillColor(HexColor(fill))
        y0 = self.y(top + h)
        if radius is None:
            c.rect(x, y0, w, h, stroke=1 if stroke else 0, fill=1 if fill else 0)
        else:
            c.roundRect(x, y0, w, h, radius, stroke=1 if stroke else 0, fill=1 if fill else 0)

    def diamond(self, x, top, w, h, fill, stroke, lw=1.4):
        c = self.c
        c.setLineWidth(lw)
        c.setStrokeColor(HexColor(stroke))
        c.setFillColor(HexColor(fill))
        p = c.beginPath()
        p.moveTo(x + w / 2, self.y(top))
        p.lineTo(x + w, self.y(top + h / 2))
        p.lineTo(x + w / 2, self.y(top + h))
        p.lineTo(x, self.y(top + h / 2))
        p.close()
        c.drawPath(p, stroke=1, fill=1)

    def circle(self, cx, cy, r, fill=None, stroke=None, lw=1.4):
        c = self.c
        c.setLineWidth(lw)
        if stroke:
            c.setStrokeColor(HexColor(stroke))
        if fill:
            c.setFillColor(HexColor(fill))
        c.circle(cx, self.y(cy), r, stroke=1 if stroke else 0, fill=1 if fill else 0)

    def line(self, pts, color=EDGE, lw=1.4, dashed=False):
        c = self.c
        c.setLineWidth(lw)
        c.setStrokeColor(color)
        c.setDash(5, 3) if dashed else c.setDash()
        p = c.beginPath()
        p.moveTo(pts[0][0], self.y(pts[0][1]))
        for (x, yv) in pts[1:]:
            p.lineTo(x, self.y(yv))
        c.drawPath(p, stroke=1, fill=0)
        c.setDash()

    def arrow(self, p0, p1, color=HexColor("#4A4A4A"), size=12):
        c = self.c
        (x0, y0), (x1, y1) = p0, p1
        d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        if d == 0:
            return
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        px, py = -uy, ux
        L, Wd = size, size * 0.55
        a = (x1, self.y(y1))
        b = (x1 - ux * L + px * Wd, self.y(y1 - uy * L + py * Wd))
        cc = (x1 - ux * L - px * Wd, self.y(y1 - uy * L - py * Wd))
        c.setFillColor(color)
        p = c.beginPath()
        p.moveTo(*a)
        p.lineTo(*b)
        p.lineTo(*cc)
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    def text_block(self, cx, cy, text, size, max_w, color=INK, bold=False, align="center", spacing=4):
        c = self.c
        fname = "CJK-B" if bold else "CJK"
        c.setFont(fname, size)
        lines = TW.wrap(lambda s: c.stringWidth(s, fname, size), text, max_w)
        lh = size * 1.32
        total = lh * len(lines) + spacing * (len(lines) - 1)
        top = cy - total / 2.0
        for ln in lines:
            w = c.stringWidth(ln, fname, size)
            x = cx - w / 2.0 if align == "center" else cx
            c.setFillColor(color)
            c.drawString(x, self.y(top + size * 1.0), ln)
            top += lh + spacing


def render(out_path):
    register_fonts()
    W, H = M.CANVAS_W * SCALE, M.CANVAS_H * SCALE
    c = pdfcanvas.Canvas(out_path, pagesize=(W, H), invariant=1)
    c.setTitle(M.TITLE)
    c.setAuthor("ClawHunt delivery agent")
    c.setSubject("S1-BP-014 会议室预订流程泳道图")
    c.scale(SCALE, SCALE)
    p = Painter(c)

    p.text_block(M.CANVAS_W / 2, 34, M.TITLE, 27, M.CANVAS_W - 200, color=HexColor("#1F3864"), bold=True)
    p.text_block(M.CANVAS_W / 2, 74, M.SUBTITLE, 13.5, M.CANVAS_W - 160, color=HexColor("#444B55"))

    for i, (lid, title, lw) in enumerate(M.LANES):
        x = M.lane_x(i)
        p.rect(x, M.HEADER_TOP, lw, M.LANE_H,
               fill="#FBFCFE" if i % 2 == 0 else "#F6F8FB", stroke="#9AA5B1", lw=1)
        p.rect(x, M.HEADER_TOP, lw, M.HEADER_H, fill="#1F3864", stroke="#1F3864", lw=1)
        p.text_block(x + lw / 2, M.HEADER_TOP + M.HEADER_H / 2, title, 18, lw - 20,
                     color=HexColor("#FFFFFF"), bold=True)

    for e in M.EDGES:
        p.line(e.points, lw=1.5, dashed=e.dashed)
        p.arrow(e.points[-2], e.points[-1])

    for n in M.NODES:
        st = STYLE[n.kind]
        if n.kind == "gateway":
            p.diamond(n.x, n.y, n.w, n.h, st["fill"], st["line"], lw=1.6)
            p.text_block(n.cx, n.cy, n.text, 12.5, n.w * 0.66)
        elif n.kind == "timer":
            r = min(n.w, n.h) / 2.0
            p.circle(n.cx, n.cy, r, fill=st["fill"], stroke=st["line"], lw=1.6)
            p.circle(n.cx, n.cy, r - 6, stroke=st["line"], lw=1)
            cr = 10
            ccy = n.cy - r * 0.55
            p.circle(n.cx, ccy, cr, stroke=st["line"], lw=1.2)
            p.line([(n.cx, ccy), (n.cx, ccy - cr * 0.78)], color=HexColor(st["line"]), lw=1.2)
            p.line([(n.cx, ccy), (n.cx + cr * 0.6, ccy + cr * 0.2)], color=HexColor(st["line"]), lw=1.2)
            p.text_block(n.cx, n.cy + r * 0.03, n.text, 9.2, r * 1.2, spacing=1)
        else:
            radius = (n.h / 2.0) if st["radius"] is None else st["radius"]
            p.rect(n.x, n.y, n.w, n.h, fill=st["fill"], stroke=st["line"], lw=1.6, radius=radius)
            p.text_block(n.cx, n.cy, n.text, 13, n.w - 16)
        if n.kind != "timer":
            c.setFont("CJK", 8.5)
            c.setFillColor(GRAY)
            c.drawString(n.x + 5, p.y(n.y + 11), n.step)

    for e in M.EDGES:
        if not e.label:
            continue
        pts = e.points
        segs, total = [], 0.0
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            ln = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
            segs.append((ln, (x0, y0), (x1, y1)))
            total += ln
        target = min(110, total * 0.45) if total >= 420 else total * 0.5
        acc, cx, cy, horizontal = 0.0, pts[0][0], pts[0][1], True
        for ln, p0, p1 in segs:
            if acc + ln >= target or ln == segs[-1][0]:
                t = 0.0 if ln == 0 else min(1.0, (target - acc) / ln)
                cx = p0[0] + (p1[0] - p0[0]) * t
                cy = p0[1] + (p1[1] - p0[1]) * t
                horizontal = abs(p1[1] - p0[1]) < 0.5
                break
            acc += ln
        fname = "CJK"
        c.setFont(fname, 11.5)
        tw = c.stringWidth(e.label, fname, 11.5)
        th = 11.5 * 1.32
        if horizontal:
            cy -= th * 0.85
        else:
            cx += tw / 2 + 9
        c.setFillColor(HexColor("#FFFFFF"))
        c.rect(cx - tw / 2 - 6, p.y(cy + th / 2 + 1), tw + 12, th + 2, stroke=0, fill=1)
        c.setFillColor(HexColor("#2B2B2B"))
        c.drawString(cx - tw / 2, p.y(cy + th / 2 - 1), e.label)

    lx, ly = M.MARGIN_X, M.LEGEND_Y
    lw = M.CANVAS_W - 2 * M.MARGIN_X
    p.rect(lx, ly, lw, 76, fill="#FFFBEA", stroke="#D6B656", lw=1.2, radius=8)
    fname = "CJK"
    c.setFont(fname, 12)
    yv = ly + 12
    for ln in TW.wrap(lambda s: c.stringWidth(s, fname, 12), M.LEGEND_TEXT, lw - 30):
        c.setFillColor(HexColor("#5B4A1F"))
        c.drawString(lx + 16, p.y(yv + 11), ln)
        yv += 12 * 1.42

    c.showPage()
    c.save()
    return (W, H)


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "diagram", "swimlane-meeting-room.pdf")
    size = render(out)
    print("PDF:", out, "%.0fx%.0f pt" % size)