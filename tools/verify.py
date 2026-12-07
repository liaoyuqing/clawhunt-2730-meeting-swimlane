# -*- coding: utf-8 -*-
"""交付物机检：16 项检查逐一 PASS/FAIL，任一 FAIL 时退出码为 1。

覆盖范围：drawio 结构与语义属性、三份产物一致性、文档表格与图的对应关系、
阈值标注覆盖率、前台代订可见性、渲染确定性、仓库卫生（无本机路径与占位符）。
日志同时写入 docs/checks/verify.log 与 docs/checks/verify.json。
"""
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import model  # noqa: E402
import render_drawio  # noqa: E402
import render_pdf  # noqa: E402
import render_png  # noqa: E402

REPO = os.path.dirname(HERE)
DRAWIO = os.path.join(REPO, "diagram", "swimlane-meeting-room.drawio")
PNG = os.path.join(REPO, "diagram", "swimlane-meeting-room.png")
PDF = os.path.join(REPO, "diagram", "swimlane-meeting-room.pdf")
DOCS = os.path.join(REPO, "docs")
CHECKS = os.path.join(DOCS, "checks")
MOCK = os.path.join(REPO, "mock", "sop-rules.sample.json")
STEPS_DOC = os.path.join(DOCS, "swimlane-steps.md")
STATUS_DOC = os.path.join(DOCS, "booking-status-enum.md")
RULES_DOC = os.path.join(DOCS, "cancellation-noshow-rules.md")

STATE_NAMES = ["已预订", "待审批", "待签到", "使用中", "已完成", "已取消", "已释放", "爽约"]
MARK = "（待客户确认）"
THRESH = re.compile(r"(\d+)\s*(?:天|分钟|小时|次)")

RESULTS = []
LOG = []


def log(line):
    print(line)
    LOG.append(line)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def md_tables(text):
    """解析 Markdown 管道表格，返回 [(header, rows)]，忽略分隔行。"""
    tables, rows, header = [], [], None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                continue
            if header is None:
                header = cells
            else:
                rows.append(cells)
        elif header is not None:
            tables.append((header, rows))
            rows, header = [], None
    if header is not None:
        tables.append((header, rows))
    return tables


def check(cid, title, ac, fn):
    try:
        detail = fn()
        ok = True
    except AssertionError as exc:
        detail, ok = str(exc), False
    except Exception as exc:  # noqa: BLE001
        detail, ok = "%s: %s" % (type(exc).__name__, exc), False
    RESULTS.append({"id": cid, "title": title, "ac": ac, "ok": ok, "detail": detail})
    log("[%s] %s %-30s %s" % ("PASS" if ok else "FAIL", cid, title, detail))


# ---------------------------------------------------------------- drawio
def load_drawio():
    root = ET.parse(DRAWIO).getroot()
    assert root.tag == "mxfile", "根元素不是 mxfile: %s" % root.tag
    diagram = root.find("diagram")
    assert diagram is not None, "缺少 diagram 元素"
    model_el = diagram.find("mxGraphModel")
    assert model_el is not None, "缺少 mxGraphModel"
    cells_root = model_el.find("root")
    assert cells_root is not None, "缺少 root"
    cells = cells_root.findall("mxCell")
    objects = cells_root.findall("object")
    lanes = [c for c in cells if "swimlane" in (c.get("style") or "")]
    edges = [c for c in cells if c.get("edge") == "1"]
    return {"root": root, "cells": cells, "objects": objects, "lanes": lanes, "edges": edges}


def v01():
    d = load_drawio()
    assert d["root"].get("agent"), "mxfile 缺少 agent 属性"
    assert len(d["cells"]) >= 40, "mxCell 数量过少: %d" % len(d["cells"])
    assert len(d["edges"]) == len(model.EDGES), "连线数不一致: drawio %d vs model %d" % (len(d["edges"]), len(model.EDGES))
    return "%d mxCell / %d object / %d edge，XML 可解析" % (len(d["cells"]), len(d["objects"]), len(d["edges"]))


def v02():
    d = load_drawio()
    titles = [c.get("value") for c in d["lanes"]]
    expected = [t for _lid, t, _w in model.LANES]
    assert len(titles) == 5, "泳道数不是 5: %d" % len(titles)
    assert titles == expected, "泳道顺序/名称不符: %s" % titles
    counts = []
    for lane, title in zip(d["lanes"], titles):
        kids = [o for o in d["objects"] if o.find("mxCell").get("parent") == lane.get("id")]
        assert len(kids) >= 1, "泳道 %s 没有节点" % title
        counts.append("%s %d" % (title, len(kids)))
    heavy = [c for c in counts if int(c.split()[-1]) >= 3]
    assert len(heavy) >= 3, "承担主要活动的泳道过少: %s" % counts
    return "5 条泳道：" + " / ".join(counts)


def v03():
    d = load_drawio()
    gws = [o for o in d["objects"] if o.get("exclusiveGateway") == "1"]
    assert len(gws) == 1, "排他网关数量应为 1: %d" % len(gws)
    gw = gws[0]
    assert gw.get("branchCount") == "3", "branchCount 不是 3: %s" % gw.get("branchCount")
    out = [c for c in d["edges"] if c.get("source") == gw.get("id")]
    assert len(out) == 3, "网关出边不是 3 条: %d" % len(out)
    labels = [c.get("value") or "" for c in out]
    assert all(labels), "网关分支缺少标签: %s" % labels
    targets = {c.get("target") for c in out}
    assert len(targets) == 3, "三分支目标重复: %s" % targets
    return "%s 三分支排他：%s → %s" % (gw.get("id"), " / ".join(labels), " / ".join(sorted(targets)))


def v04():
    d = load_drawio()
    timers = [o for o in d["objects"] if o.get("timerEvent") == "1"]
    assert len(timers) == 2, "定时事件数量应为 2: %d" % len(timers)
    ids = [o.get("id") for o in timers]
    texts = [o.get("label") or "" for o in timers]
    joined = " | ".join(texts)
    assert "定时事件" in joined, "定时事件文字缺失"
    assert "开始前" in joined, "缺少开始前提醒定时事件"
    assert "未签到" in joined, "缺少未签到自动释放定时事件"
    for tid in ids:
        inc = [c for c in d["edges"] if c.get("target") == tid]
        out = [c for c in d["edges"] if c.get("source") == tid]
        assert inc and out, "定时事件 %s 缺少入边或出边" % tid
    return "定时事件 %s（开始前提醒 / 未签到释放）" % "、".join(ids)


# ---------------------------------------------------------------- 文档表格
def steps_rows():
    for header, rows in md_tables(read(STEPS_DOC)):
        if header and header[0] == "步骤ID":
            return header, rows
    raise AssertionError("步骤说明表未找到（表头需以「步骤ID」开头）")


def v05():
    header, rows = steps_rows()
    ids = [r[0] for r in rows]
    expected = [n.step for n in model.NODES]
    assert ids == expected, "步骤表编号与模型不一致：%s" % [a for a in ids if a not in expected]
    lane_by_step = {n.step: model.lane_title(n.lane) for n in model.NODES}
    bad = []
    for r in rows:
        if not r[1] or r[1] != lane_by_step[r[0]]:
            bad.append("%s(%s≠%s)" % (r[0], r[1], lane_by_step[r[0]]))
    assert not bad, "泳道列与模型不符: %s" % bad
    empty = [r[0] for r in rows if not r[3] or not r[4]]
    assert not empty, "步骤缺少触发条件或处理规则: %s" % empty
    return "%d 个步骤，泳道列与模型逐行一致" % len(rows)


def v06():
    tables = md_tables(read(STATUS_DOC))
    state_rows = [r for header, rows in tables if "定义" in header for r in rows]
    names = [r[1] for r in state_rows]
    assert len(names) == 8, "状态枚举不是 8 个: %d" % len(names)
    assert sorted(names) == sorted(STATE_NAMES), "状态名称不符: %s" % names
    codes = [r[0] for r in state_rows]
    assert len(set(codes)) == 8, "状态编码重复: %s" % codes
    trans = [r for header, rows in tables if "起始状态" in header for r in rows]
    assert len(trans) >= 15, "流转条数过少: %d" % len(trans)
    allowed = set(STATE_NAMES) | {"（新建）"}
    bad = []
    for r in trans:
        if r[1] not in allowed or r[2] not in allowed:
            bad.append("%s:%s→%s" % (r[0], r[1], r[2]))
        if len(r[3]) < 8:
            bad.append("%s:触发条件过短" % r[0])
    assert not bad, "流转不合法: %s" % bad
    covered = {r[1] for r in trans} | {r[2] for r in trans}
    missing = [s for s in STATE_NAMES if s not in covered]
    assert not missing, "以下状态未出现在任何流转中: %s" % missing
    return "8 状态 / %d 条流转，每条含触发条件，全部状态均被流转覆盖" % len(trans)


def rules_tables():
    return [(h, rows) for h, rows in md_tables(read(RULES_DOC)) if "数值与阈值" in h]


def v07():
    tables = rules_tables()
    assert len(tables) >= 3, "规则表应至少 3 张（取消 / 爽约 / 关联阈值）: %d" % len(tables)
    total, nums, bad = 0, [], []
    for header, rows in tables:
        vi = header.index("数值与阈值")
        ci = header.index("确认状态")
        for r in rows:
            total += 1
            value = r[vi]
            segs = [s.strip() for s in value.split("；") if s.strip()]
            if not segs:
                bad.append("%s:数值列为空" % r[0])
                continue
            for s in segs:
                if not s.endswith(MARK):
                    bad.append("%s:分段未标注「待客户确认」→ %s" % (r[0], s))
                nums.extend(THRESH.findall(s))
            if r[ci] != "待客户确认":
                bad.append("%s:确认状态列不是待客户确认 → %s" % (r[0], r[ci]))
    assert not bad, "标注不合规: %s" % bad[:6]
    assert len(nums) >= 12, "可识别的数值阈值过少: %d" % len(nums)
    return "%d 条规则、%d 个数值全部标注「待客户确认」" % (total, len(nums))


# ---------------------------------------------------------------- 图文一致性
def v08():
    front = [n for n in model.NODES if n.lane == "front"]
    assert len(front) >= 3, "前台泳道节点过少: %d" % len(front)
    texts = {n.step: n.text for n in front}
    joined = " | ".join(texts.values())
    assert "代客预订" in joined, "图中看不到前台代客预订"
    assert "代客签到" in joined, "图中看不到前台代客签到"
    assert "调换房间" in joined, "图中看不到前台现场换房"
    ids = set(texts)
    step_ids = {r[0] for r in steps_rows()[1]}
    assert ids <= step_ids, "前台步骤未写入步骤说明表: %s" % (ids - step_ids)
    return "前台 %d 步：%s（含代客预订 / 代客签到 / 现场换房）" % (len(front), "、".join(sorted(ids)))


def v09():
    bad = []
    for n in model.NODES:
        if THRESH.search(n.text) and "待客户确认" not in n.text:
            bad.append("%s: %s" % (n.step, n.text.replace("\n", " / ")))
    assert not bad, "图中阈值未标注待客户确认: %s" % bad
    hits = [n.step for n in model.NODES if THRESH.search(n.text)]
    return "%d 个带数值的节点（%s）均标注「待客户确认」" % (len(hits), "、".join(hits))


def v10():
    problems = model.validate()
    assert not problems, "布局校验未通过: %s" % problems[:5]
    over = [n.step for n in model.NODES if n.x < 0 or n.y < 0 or n.right > model.CANVAS_W or n.y > model.LEGEND_Y]
    assert not over, "节点越界: %s" % over
    return "无重叠 / 无连线穿节点 / 全部正交 / 节点均在画布内（%dx%d）" % (model.CANVAS_W, model.CANVAS_H)


def v11():
    from PIL import Image
    img = Image.open(PNG)
    assert img.size == (model.CANVAS_W, model.CANVAS_H), "PNG 尺寸不符: %s" % (img.size,)
    rgb = img.convert("RGB")
    colors = rgb.getcolors(maxcolors=1 << 20)
    ncol = len(colors) if colors else 999999
    assert ncol > 500, "颜色数过少，疑似空白图: %d" % ncol
    bg_count, bg = max(colors, key=lambda item: item[0])
    ink = 1.0 - bg_count / float(model.CANVAS_W * model.CANVAS_H)
    assert 0.02 < ink < 0.75, "墨迹占比异常: %.3f" % ink
    return "%dx%d，%d 色，非底色占比 %.1f%%（底色 %s），%.0f KB" % (img.size[0], img.size[1], ncol, ink * 100, bg,
                                                      os.path.getsize(PNG) / 1024.0)


def v12():
    import fitz
    doc = fitz.open(PDF)
    assert doc.page_count == 1, "PDF 页数不是 1: %d" % doc.page_count
    page = doc[0]
    rect = page.rect
    want = (model.CANVAS_W * render_pdf.SCALE, model.CANVAS_H * render_pdf.SCALE)
    assert abs(rect.width - want[0]) < 1.5 and abs(rect.height - want[1]) < 1.5, "PDF 尺寸不符: %s" % (rect,)
    text = page.get_text()
    joined = re.sub(r"\s+", "", text)
    for lane in ["会员企业员工", "企业管理员", "前台", "财务", "会员空间平台"]:
        assert lane in joined, "PDF 文本缺少泳道名: %s" % lane
    for token in ["待客户确认", "①", "②", "③", "排他"]:
        assert token in joined, "PDF 文本缺少关键内容: %s" % token
    assert len(joined) > 800, "PDF 可提取文本过少: %d" % len(joined)
    return "1 页 %.0fx%.0fpt，可提取文本 %d 字（含 5 泳道名 / 三分支标记 / 待客户确认）" % (
        rect.width, rect.height, len(joined))


def v13():
    data = json.loads(read(MOCK))
    th = data["thresholds"]
    assert len(th) >= 8, "示例配置阈值项过少: %d" % len(th)
    assert all(isinstance(v, int) and v > 0 for v in th.values()), "阈值必须为正整数"
    states = [s["state"] for s in data["states"]]
    assert sorted(states) == sorted(STATE_NAMES), "示例状态与枚举表不一致: %s" % states
    rules_text = read(RULES_DOC)
    missing = [k for k, v in th.items() if str(v) not in rules_text]
    assert not missing, "以下阈值数值未出现在规则表: %s" % missing
    pairs = [(t["from"], t["to"]) for t in data["transitions"]]
    doc_pairs = [(r[1], r[2]) for header, rows in md_tables(read(STATUS_DOC)) if "起始状态" in header for r in rows]
    assert len(pairs) == 15, "示例流转不是 15 条: %d" % len(pairs)
    assert pairs == doc_pairs[:len(pairs)], "示例流转与枚举表表 2 不一致"
    return "%d 个阈值 / %d 条流转与枚举表表 2 一致" % (len(th), len(pairs))


# ---------------------------------------------------------------- 卫生与确定性
FORBIDDEN = [
    "local" + "host", "127.0" + ".0.1", "0.0" + ".0",
    "E:" + "\\AI", "C:" + "\\", "C:" + "/",
    "TO" + "DO", "T" + "BD", "XX" + "X", "待补" + "充",
    "cph" + "_", "ghp" + "_", "sk-" + "live", "pass" + "word",
]
TEXT_EXT = (".md", ".py", ".json", ".drawio", ".txt", ".gitignore", ".mjs", ".ps1")


def v14():
    hits = []
    for base, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in (".git", "checks", "__pycache__")]
        for name in files:
            if not name.endswith(TEXT_EXT):
                continue
            path = os.path.join(base, name)
            body = read(path)
            for token in FORBIDDEN:
                if token in body:
                    hits.append("%s: %s" % (os.path.relpath(path, REPO), token))
    assert not hits, "命中禁止内容: %s" % hits[:8]
    return "扫描 %d 个文本文件，无本机绝对路径 / 密钥 / 占位符" % sum(
        1 for base, dirs, files in os.walk(REPO) for n in files if n.endswith(TEXT_EXT))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def v15():
    tmp = tempfile.mkdtemp(prefix="verify-rebuild-")
    try:
        d1 = os.path.join(tmp, "a.drawio")
        p1 = os.path.join(tmp, "a.png")
        f1 = os.path.join(tmp, "a.pdf")
        render_drawio.write(d1)
        render_png.render(p1)
        render_pdf.render(f1)
        out = []
        for a, b in ((DRAWIO, d1), (PNG, p1), (PDF, f1)):
            ha, hb = sha(a), sha(b)
            assert ha == hb, "%s 两次渲染不一致: %s vs %s" % (os.path.basename(a), ha[:12], hb[:12])
            out.append("%s=%s" % (os.path.basename(a), ha[:12]))
        return "重建产物与仓库一致：" + " ".join(out)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def v16():
    assert len(model.NODES) == 32, "节点数不是 32: %d" % len(model.NODES)
    assert len(model.EDGES) == 36, "连线数不是 36: %d" % len(model.EDGES)
    d = load_drawio()
    assert len(d["objects"]) == 32, "drawio 节点对象数不是 32: %d" % len(d["objects"])
    steps = steps_rows()[1]
    assert len(steps) == 32, "步骤表行数不是 32: %d" % len(steps)
    files = []
    for base, dirs, names in os.walk(REPO):
        dirs[:] = [x for x in dirs if x not in (".git", "__pycache__")]
        for n in names:
            files.append(os.path.relpath(os.path.join(base, n), REPO))
    return "节点 32 / 连线 36 / 步骤表 32 行 / 仓库 %d 个文件" % len(files)


CHECKS_DEF = [
    ("V01", "drawio 结构可解析", "交付物", v01),
    ("V02", "五条岗位泳道", "AC1", v02),
    ("V03", "额度判断三分支排他网关", "AC1", v03),
    ("V04", "两个定时事件", "AC2", v04),
    ("V05", "步骤说明表与图逐行对应", "AC1", v05),
    ("V06", "8 状态枚举与流转触发条件", "AC3", v06),
    ("V07", "规则数值逐项标注待客户确认", "AC4", v07),
    ("V08", "前台代订在图中可见", "AC4", v08),
    ("V09", "图中阈值全部标注", "AC4", v09),
    ("V10", "布局无重叠无穿节点", "质量", v10),
    ("V11", "PNG 成品可打开且非空白", "交付物", v11),
    ("V12", "PDF 矢量且文本可检索", "交付物", v12),
    ("V13", "示例配置与文档一致", "一致性", v13),
    ("V14", "仓库无本机路径与占位符", "卫生", v14),
    ("V15", "重渲染产物逐字节一致", "确定性", v15),
    ("V16", "交付清单数量核对", "清单", v16),
]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    log("== 会议室预订泳道图交付机检 (S1-BP-014) ==")
    log("repo: %s" % os.path.basename(REPO))
    for cid, title, ac, fn in CHECKS_DEF:
        check(cid, title, ac, fn)
    failed = [r for r in RESULTS if not r["ok"]]
    log("")
    log("RESULT: %d checks, %d passed, %d failed" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    passed = sum(1 for r in RESULTS if r["ok"])
    log("SUMMARY: %d/%d PASS" % (passed, len(RESULTS)))
    os.makedirs(CHECKS, exist_ok=True)
    with open(os.path.join(CHECKS, "verify.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LOG) + "\n")
    with open(os.path.join(CHECKS, "verify.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"repo": "clawhunt-2730-meeting-swimlane", "checks": RESULTS,
                   "summary": {"total": len(RESULTS), "passed": passed, "failed": len(failed)}},
                  fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())