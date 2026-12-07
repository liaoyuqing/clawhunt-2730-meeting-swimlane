# -*- coding: utf-8 -*-
"""中文字体探测：不写死本机路径，按运行平台常见位置与环境变量查找。"""
import glob
import os

NAMES = {
    "nt": [("msyh.ttc", "msyhbd.ttc"), ("simhei.ttf", "simhei.ttf"), ("Deng.ttf", "Dengb.ttf")],
    "posix": [
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
        ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
        ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/PingFang.ttc"),
    ],
}


def _platform_dirs():
    if os.name == "nt":
        win = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or ""
        return [os.path.join(win, "Fonts")] if win else []
    return []


def _candidates():
    if os.name == "nt":
        for d in _platform_dirs():
            for reg, bold in NAMES["nt"]:
                yield os.path.join(d, reg), os.path.join(d, bold)
        for pat in ("*/msyh.ttc", "*/simhei.ttf"):
            for p in glob.glob(os.path.join(os.environ.get("WINDIR", ""), "Fonts", pat)):
                yield p, p
    else:
        for reg, bold in NAMES["posix"]:
            yield reg, bold
        for p in glob.glob("/usr/share/fonts/**/*CJK*.tt[cf]", recursive=True):
            yield p, p


def find():
    """返回 (regular_path, regular_index, bold_path, bold_index)。"""
    env_reg = os.environ.get("DIAGRAM_FONT")
    env_bold = os.environ.get("DIAGRAM_FONT_BOLD", env_reg)
    if env_reg and os.path.exists(env_reg):
        bold = env_bold if env_bold and os.path.exists(env_bold) else env_reg
        return (env_reg, 0, bold, 0)
    for reg, bold in _candidates():
        if reg and os.path.exists(reg):
            return (reg, 0, bold if os.path.exists(bold) else reg, 0)
    raise SystemExit("未找到可用的中文字体：请设置环境变量 DIAGRAM_FONT 指向中文 TTF/TTC 字体文件")


def describe():
    reg, ri, bold, bi = find()
    return "regular=%s bold=%s" % (os.path.basename(reg), os.path.basename(bold))


if __name__ == "__main__":
    print(describe())