# -*- coding: utf-8 -*-
"""把 model.py 输出为 drawio（mxGraph）源文件：原生泳道容器 + 语义用户对象属性。"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402

LANE_STYLE = ("swimlane;horizontal=1;startSize=%d;fillColor=#1F3864;swimlaneFillColor=#FBFCFE;"
              "strokeColor=#9AA5B1;fontColor=#FFFFFF;fontSize=18;fontStyle=1;swimlaneLine=1;html=1;") % M.HEADER_H

NODE_STYLE = {
    "task": "rounded=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=#DAE8FC;strokeColor=#6C8EBF;fontSize=13;fontColor=#222222;",
    "start": "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#D5E8D4;strokeColor=#82B366;fontSize=13;fontColor=#222222;",
    "end": "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#F8CECC;strokeColor=#B85450;fontSize=13;fontColor=#222222;",
    "gateway": "rhombus;whiteSpace=wrap;html=1;fillColor=#FFE6CC;strokeColor=#D79B00;fontSize=12;fontColor=#222222;",
    "timer": "shape=doubleEllipse;whiteSpace=wrap;html=1;fillColor=#E1D5E7;strokeColor=#9673A6;fontSize=11;fontColor=#222222;",
}

EDGE_STYLE = ("edgeStyle=none;html=1;rounded=0;endArrow=block;endFill=1;strokeColor=#5A5A5A;"
              "strokeWidth=1.5;fontSize=11;labelBackgroundColor=#FFFFFF;fontColor=#2B2B2B;")


def build():
    mxfile = ET.Element("mxfile", {
        "host": "drawio",
        "agent": "clawhunt-delivery-agent",
        "type": "device",
        "version": "24.7.17",
    })
    diagram = ET.SubElement(mxfile, "diagram", {"id": "swimlane-2730", "name": "会议室预订流程泳道图"})
    g = ET.SubElement(diagram, "mxGraphModel", {
        "dx": str(M.CANVAS_W), "dy": str(M.CANVAS_H), "grid": "1", "gridSize": "10",
        "guides": "1", "tooltips": "1", "connect": "1", "arrows": "1", "fold": "1",
        "page": "1", "pageScale": "1", "pageWidth": str(M.CANVAS_W), "pageHeight": str(M.CANVAS_H),
        "math": "0", "shadow": "0",
    })
    root = ET.SubElement(g, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    def text_cell(cid, value, x, y, w, h, size, bold=False, color="#1F3864", align="center"):
        style = ("text;html=1;strokeColor=none;fillColor=none;align=%s;verticalAlign=middle;fontSize=%d;"
                 "fontColor=%s;whiteSpace=wrap;") % (align, size, color)
        if bold:
            style += "fontStyle=1;"
        cell = ET.SubElement(root, "mxCell", {"id": cid, "value": value, "style": style, "vertex": "1", "parent": "1"})
        ET.SubElement(cell, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})

    text_cell("title", M.TITLE, 0, 14, M.CANVAS_W, 42, 26, bold=True)
    text_cell("subtitle", M.SUBTITLE, 40, 56, M.CANVAS_W - 80, 30, 13, color="#444B55")

    # 泳道容器
    for i, (lid, title, lw) in enumerate(M.LANES):
        cell = ET.SubElement(root, "mxCell", {
            "id": "lane-" + lid, "value": title, "style": LANE_STYLE, "vertex": "1", "parent": "1",
        })
        ET.SubElement(cell, "mxGeometry", {
            "x": str(M.lane_x(i)), "y": str(M.HEADER_TOP), "width": str(lw), "height": str(M.LANE_H), "as": "geometry",
        })

    # 节点：作为泳道子元素，坐标为相对泳道左上角
    for n in M.NODES:
        li = M.LANE_INDEX[n.lane]
        attrs = {
            "id": n.step,
            "label": n.text,
            "stepId": n.step,
            "kind": n.kind,
            "lane": M.lane_title(n.lane),
        }
        if n.timer:
            attrs["timerEvent"] = "1"
        if n.exclusive:
            attrs["exclusiveGateway"] = "1"
            attrs["branchCount"] = str(n.branches)
        obj = ET.SubElement(root, "object", attrs)
        cell = ET.SubElement(obj, "mxCell", {
            "style": NODE_STYLE[n.kind], "vertex": "1", "parent": "lane-" + n.lane,
        })
        ET.SubElement(cell, "mxGeometry", {
            "x": str(round(n.x - M.lane_x(li), 2)),
            "y": str(round(n.y - M.HEADER_TOP, 2)),
            "width": str(n.w), "height": str(n.h), "as": "geometry",
        })

    # 连线
    for e in M.EDGES:
        style = EDGE_STYLE + ("dashed=1;" if e.dashed else "")
        cell = ET.SubElement(root, "mxCell", {
            "id": e.eid, "value": e.label, "style": style, "edge": "1", "parent": "1",
            "source": e.src, "target": e.dst,
        })
        geo = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        arr = ET.SubElement(geo, "Array", {"as": "points"})
        for (px, py) in e.points[1:-1]:
            ET.SubElement(arr, "mxPoint", {"x": str(px), "y": str(py)})

    # 图例
    legend = ET.SubElement(root, "mxCell", {
        "id": "legend",
        "value": M.LEGEND_TEXT,
        "style": ("rounded=1;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;"
                  "fillColor=#FFFBEA;strokeColor=#D6B656;fontSize=12;fontColor=#5B4A1F;"),
        "vertex": "1", "parent": "1",
    })
    ET.SubElement(legend, "mxGeometry", {
        "x": str(M.MARGIN_X), "y": str(M.LEGEND_Y), "width": str(M.CANVAS_W - 2 * M.MARGIN_X),
        "height": "76", "as": "geometry",
    })

    ET.indent(mxfile, space="  ")
    return mxfile


def write(path):
    tree = build()
    xml = ET.tostring(tree, encoding="unicode")
    header = "<!DOCTYPE mxfile SYSTEM \"http://www.jgraph.com/mxfile.dtd\">\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header)
        fh.write(xml)
        fh.write("\n")
    return path


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "diagram", "swimlane-meeting-room.drawio")
    write(out)
    print("DRAWIO:", out)