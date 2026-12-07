# -*- coding: utf-8 -*-
"""一键重建三份产物：布局自检 → drawio / PNG / PDF → 摘要写入 docs/checks/build.log。"""
import hashlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import model  # noqa: E402
import render_drawio  # noqa: E402
import render_pdf  # noqa: E402
import render_png  # noqa: E402

REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "diagram")
CHECKS = os.path.join(REPO, "docs", "checks")
LOG = []


def log(line):
    print(line)
    LOG.append(line)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    started = time.time()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(CHECKS, exist_ok=True)
    log("== build clawhunt-2730-meeting-swimlane ==")
    problems = model.validate()
    if problems:
        for item in problems:
            log("[FAIL] %s" % item)
        return 1
    log("layout: 节点 %d / 连线 %d / 泳道 %d，重叠与正交校验通过" % (
        len(model.NODES), len(model.EDGES), len(model.LANES)))

    targets = [
        ("drawio", os.path.join(OUT, "swimlane-meeting-room.drawio"), render_drawio.write),
        ("png", os.path.join(OUT, "swimlane-meeting-room.png"), render_png.render),
        ("pdf", os.path.join(OUT, "swimlane-meeting-room.pdf"), render_pdf.render),
    ]
    for kind, path, fn in targets:
        fn(path)
        size = os.path.getsize(path)
        log("%-6s %8.1f KB  sha256=%s  %dx%d canvas" % (kind, size / 1024.0, sha256(path)[:16],
                                                    model.CANVAS_W, model.CANVAS_H))
    log("elapsed: %.1fs" % (time.time() - started))
    log("next: python tools/verify.py")
    with open(os.path.join(CHECKS, "build.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LOG) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())