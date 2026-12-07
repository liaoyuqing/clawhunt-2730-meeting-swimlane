# -*- coding: utf-8 -*-
"""中日韩文本换行：按字符断行、ASCII 词不断开。PNG 与 PDF 共用。"""

BREAK_AFTER = "，。；：、）」』】"


def tokens(text):
    out, buf = [], ""
    for ch in text:
        if ch == " ":
            if buf:
                out.append(buf)
                buf = ""
            out.append(" ")
        elif ord(ch) < 128 and ch not in "，。；：、（）「」→≥＜":
            buf += ch
        else:
            if buf:
                out.append(buf)
                buf = ""
            out.append(ch)
    if buf:
        out.append(buf)
    return out


def wrap(measure, text, max_w):
    """measure(str) -> 宽度；返回按 max_w 折行后的行列表。"""
    lines = []
    for para in text.split("\n"):
        cur = ""
        for tok in tokens(para):
            cand = cur + tok
            if measure(cand) <= max_w or not cur:
                cur = cand
            else:
                lines.append(cur.rstrip())
                cur = "" if tok == " " else tok
        lines.append(cur.rstrip())
    return [ln for ln in lines if ln != ""] or [""]