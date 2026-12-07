# -*- coding: utf-8 -*-
"""把 model.py 渲染成 PNG（PIL，矢量形状 + 真实中文字体）。"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts as F  # noqa: E402
import model as M  # noqa: E402
import textwrap_cjk as TW  # noqa: E402

SS = 2  # 超采样倍数，输出前降采样，形状与文字边缘更干净

INK = (0x33, 0x33, 0x33)
EDGE = (0x5A, 0x5A, 0x5A)
GRAY = (0x8A, 0x8A, 0x8A)

STYLE = {
    "task":    {"fill": (0xDA, 0xE8, 0xFC), "line": (0x6C, 0x8E, 0xBF), "radius": 10},
    "start":   {"fill": (0xD5, 0xE8, 0xD4), "line": (0x82, 0xB3, 0x66), "radius": None},
    "end":     {"fill": (0xF8, 0xCE, 0xCC), "line": (0xB8, 0x54, 0x50), "radius": None},
    "gateway": {"fill": (0xFF, 0xE6, 0xCC), "line": (0xD7, 0x9B, 0x00), "radius": None},
    "timer":   {"fill": (0xE1, 0xD5, 0xE7), "line": (0x96, 0x73, 0xA6), "radius": None},
}

_FONT_CACHE = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _FONT_CACHE:
        reg, ri, bd, bi = F.find()
        path, idx = (bd, bi) if bold else (reg, ri)
        _FONT_CACHE[key] = ImageFont.truetype(path, int(round(size * SS)), index=idx)
    return _FONT_CACHE[key]


def wrap(draw, text, fnt, max_w):
    return TW.wrap(lambda s: draw.textlength(s, font=fnt), text, max_w)

def text_block(draw, cx, cy, text, size, max_w, color=INK, bold=False, align="center", spacing=4):
    fnt = font(size, bold)
    lines = wrap(draw, text, fnt, max_w)
    lh = size * SS * 1.32
    total = lh * len(lines) + spacing * SS * (len(lines) - 1)
    y = cy - total / 2.0
    for ln in lines:
        w = draw.textlength(ln, font=fnt)
        if align == "center":
            x = cx - w / 2.0
        else:
            x = cx
        draw.text((x, y), ln, font=fnt, fill=color)
        y += lh + spacing * SS
    return total


def _w(px):
    return max(1, int(round(px)))


def rounded(draw, box, radius, fill, line, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=line, width=_w(width))


def draw_node(draw, n):
    st = STYLE[n.kind]
    box = [n.x * SS, n.y * SS, n.right * SS, n.bottom * SS]
    w, h = box[2] - box[0], box[3] - box[1]
    if n.kind == "gateway":
        pts = [(box[0] + w / 2, box[1]), (box[2], box[1] + h / 2),
               (box[0] + w / 2, box[3]), (box[0], box[1] + h / 2)]
        draw.polygon(pts, fill=st["fill"])
        draw.line(pts + [pts[0]], fill=st["line"], width=_w(2 * SS), joint="curve")
        text_block(draw, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, n.text, 12.5, w * 0.66)
    elif n.kind == "timer":
        r = min(w, h) / 2
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=st["fill"], outline=st["line"], width=_w(2 * SS))
        r2 = r - 6 * SS
        draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=st["line"], width=_w(1 * SS))
        # 时钟（双圈事件里的 timer 指针），置于圆内上方，文字在其下
        cr = 10 * SS
        ccy = cy - r * 0.55
        draw.ellipse([cx - cr, ccy - cr, cx + cr, ccy + cr], outline=st["line"], width=_w(1.4 * SS))
        draw.line([cx, ccy, cx, ccy - cr * 0.78], fill=st["line"], width=_w(1.4 * SS))
        draw.line([cx, ccy, cx + cr * 0.6, ccy + cr * 0.2], fill=st["line"], width=_w(1.4 * SS))
        text_block(draw, cx, cy + r * 0.03, n.text, 9.2, r * 1.2, spacing=1)
    else:
        radius = (n.h * SS / 2.0) if st["radius"] is None else st["radius"] * SS
        rounded(draw, box, radius, st["fill"], st["line"], width=_w(2 * SS))
        text_block(draw, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, n.text, 13, w - 16 * SS)
    if n.kind != "timer":
        fnt = font(8.5)
        draw.text((box[0] + 5 * SS, box[1] + 3 * SS), n.step, font=fnt, fill=GRAY)


def draw_dashed(draw, pts, color, width, dash=12, gap=7):
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        if length == 0:
            continue
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        pos = 0.0
        while pos < length:
            end = min(pos + dash * SS, length)
            draw.line([(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)], fill=color, width=width)
            pos = end + gap * SS


def arrow_head(draw, p0, p1, color, size=12):
    (x0, y0), (x1, y1) = p0, p1
    d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    if d == 0:
        return
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    px, py = -uy, ux
    L, Wd = size * SS, size * 0.55 * SS
    a = (x1, y1)
    b = (x1 - ux * L + px * Wd, y1 - uy * L + py * Wd)
    c = (x1 - ux * L - px * Wd, y1 - uy * L - py * Wd)
    draw.polygon([a, b, c], fill=color)


def edge_label(draw, e):
    if not e.label:
        return
    pts = [(p[0] * SS, p[1] * SS) for p in e.points]
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ln = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        segs.append((ln, (x0, y0), (x1, y1)))
        total += ln
    if total == 0:
        return
    # 标签靠近起点：长路径取全程 18% 处，短路径取中点，读图时标签紧贴分支出口
    target = min(110 * SS, total * 0.45) if total >= 420 * SS else total * 0.5
    acc = 0.0
    horizontal = True
    for ln, p0, p1 in segs:
        if acc + ln >= target or ln == segs[-1][0]:
            t = 0.0 if ln == 0 else min(1.0, (target - acc) / ln)
            cx = p0[0] + (p1[0] - p0[0]) * t
            cy = p0[1] + (p1[1] - p0[1]) * t
            horizontal = abs(p1[1] - p0[1]) < 0.5
            break
        acc += ln
    fnt = font(11.5)
    tw = draw.textlength(e.label, font=fnt)
    th = 11.5 * SS * 1.32
    if horizontal:
        cy -= th * 0.85
    else:
        cx += tw / 2 + 9 * SS
    box = [cx - tw / 2 - 6 * SS, cy - th / 2 - 1 * SS, cx + tw / 2 + 6 * SS, cy + th / 2 + 1 * SS]
    draw.rounded_rectangle(box, radius=4 * SS, fill=(255, 255, 255))
    draw.text((cx - tw / 2, cy - th / 2 - 1 * SS), e.label, font=fnt, fill=(0x2B, 0x2B, 0x2B))


def render(out_path, scale=1.0):
    W, H = int(M.CANVAS_W * SS), int(M.CANVAS_H * SS)
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # 标题
    text_block(draw, W / 2, 34 * SS, M.TITLE, 27, W - 200 * SS, color=(0x1F, 0x38, 0x64), bold=True)
    text_block(draw, W / 2, 72 * SS, M.SUBTITLE, 13.5, W - 160 * SS, color=(0x44, 0x4B, 0x55))

    # 泳道
    for i, (lid, title, lw) in enumerate(M.LANES):
        x = M.lane_x(i)
        top = M.HEADER_TOP
        draw.rectangle([x * SS, top * SS, (x + lw) * SS, (top + M.LANE_H) * SS],
                       fill=(0xFC, 0xFD, 0xFE) if i % 2 == 0 else (0xF7, 0xF9, 0xFC), outline=(0x9A, 0xA5, 0xB1), width=_w(1 * SS))
        draw.rectangle([x * SS, top * SS, (x + lw) * SS, (top + M.HEADER_H) * SS],
                       fill=(0x1F, 0x38, 0x64), outline=(0x1F, 0x38, 0x64))
        text_block(draw, (x + lw / 2) * SS, (top + M.HEADER_H / 2) * SS, title, 18, (lw - 20) * SS,
                   color=(255, 255, 255), bold=True)

    # 连线
    for e in M.EDGES:
        pts = [(p[0] * SS, p[1] * SS) for p in e.points]
        if e.dashed:
            draw_dashed(draw, pts, (0x7A, 0x7A, 0x7A), _w(1.6 * SS))
        else:
            draw.line(pts, fill=EDGE, width=_w(1.6 * SS), joint="curve")
        arrow_head(draw, pts[-2], pts[-1], (0x4A, 0x4A, 0x4A))

    # 节点
    for n in M.NODES:
        draw_node(draw, n)

    # 连线标签（盖在连线上）
    for e in M.EDGES:
        edge_label(draw, e)

    # 图例
    lx, ly = M.MARGIN_X, M.LEGEND_Y
    lw = M.CANVAS_W - 2 * M.MARGIN_X
    draw.rounded_rectangle([lx * SS, ly * SS, (lx + lw) * SS, (ly + 76) * SS], radius=8 * SS,
                           fill=(0xFF, 0xFB, 0xEA), outline=(0xD6, 0xB6, 0x56), width=_w(1.5 * SS))
    fnt = font(12)
    y = (ly + 12) * SS
    for ln in wrap(draw, M.LEGEND_TEXT, fnt, (lw - 30) * SS):
        draw.text(((lx + 16) * SS, y), ln, font=fnt, fill=(0x5B, 0x4A, 0x1F))
        y += 12 * SS * 1.42

    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img = img.resize((img.width // SS, img.height // SS), Image.LANCZOS)
    img.save(out_path, "PNG", optimize=True)
    return img.size


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diagram", "swimlane-meeting-room.png")
    size = render(out)
    print("PNG:", out, size)