# -*- coding: utf-8 -*-
"""会议室预订泳道图的单一数据源。

drawio / PNG / PDF 三份产物与 docs 下的表格校验全部从本模型派生，
任何几何或文案改动只改这里，避免三份产物互相不一致。
"""
from dataclasses import dataclass, field

TITLE = "会议室预订流程泳道图：冲突校验、额度扣减、签到释放与计费"
SUBTITLE = ("S1-BP-014 · 会员空间平台 · 泳道到岗位：会员企业员工 / 企业管理员 / 前台 / 财务 / 会员空间平台 · "
            "图中数值均为建议值，逐项标注「待客户确认」")

MARGIN_X = 30
HEADER_TOP = 100
HEADER_H = 64
ROW0 = 210
ROW_H = 160
ROW_COUNT = 21
LANE_H = HEADER_H + 3450
LEGEND_Y = 3575
LEGEND_TEXT = (
    "图例：圆角矩形＝任务/活动；菱形＝排他网关（XOR，仅一条分支被激活）；双圈＝定时事件（timer）；"
    "胶囊＝起点/终点；虚线＝中断或异常路径。节点左上角编号对应 docs/swimlane-steps.md 步骤说明表，"
    "状态编号对应 docs/booking-status-enum.md。\n"
    "金额一律以「分」为整数存储。图中所有阈值均为建议值，逐项标注「待客户确认」；若核心团队提供访谈纪要与 SOP 卡片，"
    "以访谈纪要为准修订，并在修订记录中标注修订来源。"
)
CANVAS_W = 2400
CANVAS_H = 3665

LANES = [
    ("member", "会员企业员工", 430),
    ("admin", "企业管理员", 430),
    ("front", "前台", 430),
    ("finance", "财务", 430),
    ("platform", "会员空间平台", 620),
]
LANE_INDEX = {lid: i for i, (lid, _, _) in enumerate(LANES)}


def lane_x(index):
    x = MARGIN_X
    for i in range(index):
        x += LANES[i][2]
    return x


def lane_cx(index):
    return lane_x(index) + LANES[index][2] / 2.0


def row_y(row):
    return ROW0 + (row - 1) * ROW_H


@dataclass
class Node:
    step: str
    lane: str
    row: int
    kind: str
    text: str
    w: float = 280
    h: float = 84
    x: float = None
    y: float = None
    # 语义标记（写入 drawio 用户对象属性，供校验与读者检索）
    timer: bool = False
    exclusive: bool = False
    branches: int = 0

    def __post_init__(self):
        li = LANE_INDEX[self.lane]
        if self.x is None:
            self.x = lane_x(li) + (LANES[li][2] - self.w) / 2.0
        if self.y is None:
            self.y = row_y(self.row)

    @property
    def cx(self):
        return self.x + self.w / 2.0

    @property
    def cy(self):
        return self.y + self.h / 2.0

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def rect(self):
        return (self.x, self.y, self.w, self.h)


# ---------------------------------------------------------------- 节点
# 泳道编号 L1 会员企业员工 / L2 企业管理员 / L3 前台 / L4 财务 / L5 会员空间平台
P = "platform"
NODES = [
    Node("S01", "member", 1, "start", "起点：会员在小程序\n选择会议室与时段", w=280),
    Node("S02", "front", 1, "task", "前台代客预订\n（代客选房并下单）", w=280),
    Node("S03", P, 2, "task", "校验时段冲突与预订权限：\n会员等级可订范围 / 最多提前 14 天（待客户确认）\n单次时长上限（待客户确认）", w=420, h=104),
    Node("S04", P, 3, "gateway", "校验通过？", w=240, h=124),
    Node("S05", "member", 3, "task", "调整时段或放弃预订\n（提示冲突 / 超限原因）", w=290),
    Node("S06", P, 4, "gateway", "权益额度判断\n（排他）", w=250, h=130, exclusive=True, branches=3),
    Node("S07", P, 5, "task", "① 额度内：直接预订\n并扣减权益额度", w=250, x=lane_x(4) + 20),
    Node("S08", P, 5, "task", "② 超额度：按价目表\n计费并记录预估费用", w=250, x=lane_x(4) + 330),
    Node("S09", "admin", 5, "task", "企业管理员审批预订申请\n（状态=待审批）\n审批通过 / 驳回", w=290, h=104),
    Node("S10", P, 6, "task", "预订成功：状态=已预订 → 待签到\n发送预订成功通知（模板消息）", w=420, h=104),
    Node("S11", "member", 7, "task", "收到驳回通知：\n调整申请或放弃", w=280),
    Node("S12", P, 7, "timer", "定时事件\n开始前\n15 分钟\n待客户确认", w=130, h=130, timer=True),
    Node("S13", "member", 8, "task", "到场签到\n（小程序扫码签到）", w=280),
    Node("S14", "front", 8, "task", "前台现场签到 / 核验身份\n（代客签到）", w=290),
    Node("S15", P, 9, "gateway", "开始后 15 分钟内\n已签到？\n（待客户确认）", w=300, h=140),
    Node("S16", "member", 10, "task", "使用中（状态=使用中）\n如需延长：提交延长申请", w=300),
    Node("S17", P, 10, "timer", "定时事件\n未签到\n15 分钟\n待客户确认", w=130, h=130, timer=True),
    Node("S18", "front", 11, "task", "前台现场调换房间\n（代客换房）", w=280),
    Node("S19", P, 11, "task", "自动释放预订（状态=已释放）\n记录 1 次爽约（待客户确认）\n通知会员与前台", w=400, h=112),
    Node("S20", P, 12, "gateway", "后续 / 目标时段\n是否空闲？", w=270, h=130),
    Node("S21", P, 13, "task", "同意延长 → 更新占用时段\n换房成功 → 更新房间与时段", w=400, h=104),
    Node("S22", P, 14, "task", "使用结束：记录实际使用时长\n（状态=已完成）", w=360, h=104),
    Node("S23", P, 15, "task", "超额费用按价目表计算（金额以「分」整数存储）\n→ 生成账单明细", w=420, h=104),
    Node("S24", "finance", 16, "task", "月度汇总：\n生成月度账单", w=300, h=90),
    Node("S25", "finance", 17, "task", "催缴子流程：\n账单提醒与催缴", w=300, h=90),
    Node("S26", P, 17, "end", "终点：使用记录生成，\n超额部分进入月度账单", w=380, h=90),
    Node("S27", "member", 18, "task", "取消申请\n（已预订 / 待签到，填写原因）", w=320, h=90),
    Node("S28", "front", 18, "task", "前台代客取消\n（代客提交取消申请）", w=290, h=90),
    Node("S29", P, 19, "task", "判定取消时点：\n开始前 ≥2 小时（待客户确认）不扣额度\n<2 小时（待客户确认）按预订时长扣额度\n→ 状态=已取消", w=440, h=132),
    Node("S30", "member", 20, "end", "收到取消结果\n与额度变动通知", w=280, h=90),
    Node("S31", P, 20, "task", "爽约判定与限制：单月爽约 >3 次 → 限制预订 7 天\n（状态=爽约）（待客户确认）", w=440, h=120),
    Node("S32", "member", 21, "end", "收到预订限制通知\n7 天内不可预订（待客户确认）", w=310, h=90),
]
NODE = {n.step: n for n in NODES}


@dataclass
class Edge:
    eid: str
    src: str
    dst: str
    label: str = ""
    dashed: bool = False
    points: list = field(default_factory=list)


def _pt(step, side, frac=0.5):
    n = NODE[step]
    if side == "top":
        return (n.x + n.w * frac, n.y)
    if side == "bottom":
        return (n.x + n.w * frac, n.bottom)
    if side == "left":
        return (n.x, n.y + n.h * frac)
    if side == "right":
        return (n.right, n.y + n.h * frac)
    raise ValueError(side)


def _route(eid, src, dst, pts, label="", dashed=False):
    return Edge(eid, src, dst, label, dashed, [tuple(map(float, p)) for p in pts])


def build_edges():
    LX4 = lane_x(4)
    ch_lane = LX4 + 20       # 平台泳道左侧通道（取消中断路径）
    ch_neg = LX4 + 50        # 延长/换房 回边通道
    ch_neg2 = LX4 + 75       # 拒绝延长 回边通道
    ch_flt = lane_x(4) + LANES[4][2] - 70   # 右侧通道（爽约）
    ch_flt2 = lane_x(4) + LANES[4][2] - 40  # 右侧通道（换房复核）
    E = []
    E.append(_route("e01", "S01", "S03", [_pt("S01", "bottom", 0.4), (NODE["S01"].x + NODE["S01"].w * 0.4, 330),
                                          (1980, 330), (1980, NODE["S03"].y)]))
    E.append(_route("e02", "S02", "S03", [_pt("S02", "bottom", 0.5), (NODE["S02"].cx, 344),
                                          (2130, 344), (2130, NODE["S03"].y)]))
    E.append(_route("e03", "S03", "S04", [_pt("S03", "bottom", 0.5), (NODE["S03"].cx, NODE["S04"].y)]))
    E.append(_route("e04", "S04", "S05", [_pt("S04", "left"), (NODE["S05"].right, NODE["S04"].cy)], "否：冲突 / 超限"))
    E.append(_route("e05", "S05", "S01", [_pt("S05", "top", 0.5), _pt("S01", "bottom", 0.5)], "重新选择时段"))
    E.append(_route("e06", "S04", "S06", [_pt("S04", "bottom"), (NODE["S04"].cx, NODE["S06"].y)], "是：校验通过"))
    E.append(_route("e07", "S06", "S07", [_pt("S06", "bottom", 0.5), (NODE["S06"].cx, 828),
                                          (NODE["S07"].cx, 828), (NODE["S07"].cx, NODE["S07"].y)], "① 额度内"))
    E.append(_route("e08", "S06", "S08", [_pt("S06", "bottom", 0.5), (NODE["S06"].cx, 828),
                                          (NODE["S08"].cx, 828), (NODE["S08"].cx, NODE["S08"].y)], "② 超额度"))
    E.append(_route("e09", "S06", "S09", [_pt("S06", "left"), (NODE["S09"].cx, NODE["S06"].cy),
                                          (NODE["S09"].cx, NODE["S09"].y)], "③ 需企业审批"))
    E.append(_route("e10", "S07", "S10", [_pt("S07", "bottom"), (NODE["S07"].cx, 978),
                                          (1975, 978), (1975, NODE["S10"].y)]))
    E.append(_route("e11", "S08", "S10", [_pt("S08", "bottom"), (NODE["S08"].cx, 978),
                                          (2125, 978), (2125, NODE["S10"].y)]))
    E.append(_route("e12", "S09", "S10", [_pt("S09", "bottom", 0.62), (NODE["S09"].x + NODE["S09"].w * 0.62, 988),
                                          (2050, 988), (2050, NODE["S10"].y)], "审批通过"))
    E.append(_route("e13", "S09", "S11", [_pt("S09", "bottom", 0.25), (NODE["S09"].x + NODE["S09"].w * 0.25, 1000),
                                          (NODE["S11"].cx, 1000), (NODE["S11"].cx, NODE["S11"].y)], "驳回"))
    E.append(_route("e14", "S10", "S12", [_pt("S10", "bottom"), (NODE["S10"].cx, NODE["S12"].y)]))
    E.append(_route("e15", "S12", "S13", [_pt("S12", "bottom"), (NODE["S12"].cx, 1300),
                                          (NODE["S13"].cx, 1300), (NODE["S13"].cx, NODE["S13"].y)]))
    E.append(_route("e16", "S13", "S15", [_pt("S13", "bottom"), (NODE["S13"].cx, 1448),
                                          (NODE["S15"].right + 60, 1448),
                                          (NODE["S15"].right + 60, NODE["S15"].cy),
                                          (NODE["S15"].right, NODE["S15"].cy)]))
    E.append(_route("e17", "S14", "S15", [_pt("S14", "bottom"), (NODE["S14"].cx, 1476),
                                          (NODE["S15"].cx, 1476), (NODE["S15"].cx, NODE["S15"].y)]))
    E.append(_route("e18", "S15", "S16", [_pt("S15", "left"), (NODE["S16"].cx, NODE["S15"].cy),
                                          (NODE["S16"].cx, NODE["S16"].y)], "是：已签到"))
    E.append(_route("e19", "S15", "S17", [_pt("S15", "bottom"), (NODE["S17"].x + NODE["S17"].w / 2, NODE["S17"].y)], "否：未签到"))
    E.append(_route("e20", "S17", "S19", [_pt("S17", "bottom"), (NODE["S17"].x + NODE["S17"].w / 2, NODE["S19"].y)]))
    E.append(_route("e21", "S16", "S20", [_pt("S16", "bottom"), (NODE["S16"].cx, 1775),
                                          (ch_neg, 1775), (ch_neg, 2030), (NODE["S20"].x, 2030)], "延长申请"))
    E.append(_route("e22", "S18", "S20", [_pt("S18", "bottom"), (NODE["S18"].cx, 1930),
                                          (ch_flt2, 1930), (ch_flt2, 2030), (NODE["S20"].right, 2030)], "换房：复核目标房间"))
    E.append(_route("e23", "S20", "S21", [_pt("S20", "bottom"), (NODE["S21"].cx, NODE["S21"].y)], "是：同意"))
    E.append(_route("e24", "S20", "S22", [_pt("S20", "bottom", 0.75), (NODE["S20"].x + NODE["S20"].w * 0.75, 2115),
                                          (ch_neg2, 2115), (ch_neg2, NODE["S22"].cy), (NODE["S22"].x, NODE["S22"].cy)], "否：拒绝"))
    E.append(_route("e25", "S21", "S22", [_pt("S21", "bottom"), (NODE["S21"].cx, NODE["S22"].y)]))
    E.append(_route("e26", "S22", "S23", [_pt("S22", "bottom"), (NODE["S22"].cx, NODE["S23"].y)]))
    E.append(_route("e27", "S23", "S24", [_pt("S23", "left"), (NODE["S24"].cx, NODE["S23"].cy),
                                          (NODE["S24"].cx, NODE["S24"].y)], "账单明细（分）"))
    E.append(_route("e28", "S24", "S25", [_pt("S24", "bottom"), (NODE["S24"].cx, NODE["S25"].y)]))
    E.append(_route("e29", "S23", "S26", [_pt("S23", "bottom"), (NODE["S23"].cx, NODE["S26"].y)], "超额部分进入月度账单"))
    E.append(_route("e30", "S25", "S26", [_pt("S25", "right"), (NODE["S26"].x, NODE["S25"].cy)]))
    # 取消：中断路径，沿平台泳道左侧通道下行到员工泳道
    E.append(_route("e31", "S10", "S27", [_pt("S10", "left", 0.15), (ch_lane, NODE["S10"].y + NODE["S10"].h * 0.15),
                                          (ch_lane, 2915), (60, 2915), (60, NODE["S27"].cy),
                                          (NODE["S27"].x, NODE["S27"].cy)], "中断：取消（已预订 / 待签到）", dashed=True))
    E.append(_route("e32", "S27", "S29", [_pt("S27", "bottom", 0.5), (NODE["S27"].cx, 3150),
                                          (NODE["S29"].x, 3150)], "提交取消"))
    E.append(_route("e33", "S28", "S29", [_pt("S28", "right"), (ch_neg, NODE["S28"].cy),
                                          (ch_neg, 3150), (NODE["S29"].x, 3150)]))
    E.append(_route("e34", "S29", "S30", [_pt("S29", "bottom", 0.35), (NODE["S29"].x + NODE["S29"].w * 0.35, 3245),
                                          (NODE["S30"].cx, 3245), (NODE["S30"].cx, NODE["S30"].y)]))
    # 爽约：自动释放后判定，沿右侧通道下行
    E.append(_route("e35", "S19", "S31", [_pt("S19", "right", 0.6), (ch_flt, NODE["S19"].y + NODE["S19"].h * 0.6),
                                          (ch_flt, NODE["S31"].cy), (NODE["S31"].right, NODE["S31"].cy)],
                    "释放后判定未签到 → 爽约", dashed=True))
    E.append(_route("e36", "S31", "S32", [_pt("S31", "bottom", 0.4), (NODE["S31"].x + NODE["S31"].w * 0.4, 3380),
                                          (NODE["S32"].cx, 3380), (NODE["S32"].cx, NODE["S32"].y)]))
    return E


EDGES = build_edges()
EDGE = {e.eid: e for e in EDGES}


def _seg_hits_rect(p, q, rect, pad=2.0):
    x, y, w, h = rect
    x0, y0, x1, y1 = x - pad, y - pad, x + w + pad, y + h + pad
    (ax, ay), (bx, by) = p, q
    if abs(ax - bx) < 0.01:
        if not (x0 < ax < x1):
            return False
        lo, hi = sorted((ay, by))
        return min(hi, y1) - max(lo, y0) > 0.01
    if abs(ay - by) < 0.01:
        if not (y0 < ay < y1):
            return False
        lo, hi = sorted((ax, bx))
        return min(hi, x1) - max(lo, x0) > 0.01
    return False


def validate():
    """几何自检：节点不重叠、连线不穿过任何非端点节点。"""
    problems = []
    ns = list(NODES)
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            ox = min(a.right, b.right) - max(a.x, b.x)
            oy = min(a.bottom, b.bottom) - max(a.y, b.y)
            if ox > 0 and oy > 0:
                problems.append("节点重叠: %s / %s" % (a.step, b.step))
    for e in EDGES:
        pts = e.points
        for k in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[k], pts[k + 1]
            if abs(ax - bx) > 0.5 and abs(ay - by) > 0.5:
                problems.append("连线 %s 段%d 非正交（%.1f,%.1f -> %.1f,%.1f）" % (e.eid, k, ax, ay, bx, by))
        for k in range(len(pts) - 1):
            for n in NODES:
                if n.step in (e.src, e.dst):
                    continue
                if _seg_hits_rect(pts[k], pts[k + 1], n.rect):
                    problems.append("连线 %s 段%d 穿过节点 %s" % (e.eid, k, n.step))
    return problems


def lane_of(step):
    return NODE[step].lane


def lane_title(lid):
    return dict((l[0], l[1]) for l in LANES)[lid]


if __name__ == "__main__":
    print("nodes:", len(NODES), "edges:", len(EDGES), "lanes:", len(LANES))
    for p in validate():
        print("LAYOUT:", p)