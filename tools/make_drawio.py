# -*- coding: utf-8 -*-
"""生成 5 张示意图的 draw.io 源文件（可直接在 app.diagrams.net 打开编辑）。
输出目录：D:\\分布式数据\\drawio\\
"""
import os
from xml.sax.saxutils import escape

OUT = r"D:\分布式数据\drawio"
os.makedirs(OUT, exist_ok=True)

FONT = "fontFamily=Microsoft YaHei;"
BLUE = "fillColor=#dae8fc;strokeColor=#6c8ebf;"
GRAY = "fillColor=#f5f5f5;strokeColor=#999999;"
RED = "fillColor=#f8cecc;strokeColor=#b85450;"
GREEN = "fillColor=#d5e8d4;strokeColor=#82b366;"
ORANGE = "fillColor=#ffe6cc;strokeColor=#d79b00;"
WHITE = "fillColor=#ffffff;strokeColor=#6c8ebf;"


class D:
    def __init__(self, name):
        self.name = name
        self.cells = []
        self.n = 1

    def _id(self, p="c"):
        self.n += 1
        return "%s%d" % (p, self.n)

    def box(self, label, x, y, w, h, style=BLUE, fs=12, bold=False, align="center"):
        cid = self._id()
        st = ("rounded=0;whiteSpace=wrap;html=1;%s%sfontSize=%d;align=%s;verticalAlign=middle;"
              % (FONT, style, fs, align))
        if bold:
            st += "fontStyle=1;"
        self.cells.append(
            '<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1">'
            '<mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
            % (cid, escape(label), st, x, y, w, h))
        return cid

    def text(self, label, x, y, w, h, fs=11, color="#333333", align="left"):
        cid = self._id("t")
        st = ("text;html=1;%sfontSize=%d;fontColor=%s;align=%s;verticalAlign=middle;"
              % (FONT, fs, color, align))
        self.cells.append(
            '<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1">'
            '<mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
            % (cid, escape(label), st, x, y, w, h))
        return cid

    def line(self, x1, y1, x2, y2, dashed=False, color="#666666"):
        cid = self._id("l")
        st = "endArrow=none;html=1;strokeColor=%s;" % color
        if dashed:
            st += "dashed=1;"
        self.cells.append(
            '<mxCell id="%s" value="" style="%s" edge="1" parent="1">'
            '<mxGeometry relative="1" as="geometry"><mxPoint x="%d" y="%d" as="sourcePoint"/>'
            '<mxPoint x="%d" y="%d" as="targetPoint"/></mxGeometry></mxCell>'
            % (cid, st, x1, y1, x2, y2))
        return cid

    def arrow(self, src, tgt, label="", dashed=False, color="#333333", both=False, fs=11):
        cid = self._id("e")
        st = ("endArrow=classic;html=1;strokeColor=%s;%sfontSize=%d;labelBackgroundColor=#ffffff;"
              % (color, FONT, fs))
        if dashed:
            st += "dashed=1;"
        if both:
            st += "startArrow=classic;"
        self.cells.append(
            '<mxCell id="%s" value="%s" style="%s" edge="1" parent="1" source="%s" target="%s">'
            '<mxGeometry relative="1" as="geometry"/></mxCell>'
            % (cid, escape(label), st, src, tgt))

    def save(self, fname):
        xml = ('<mxfile host="app.diagrams.net" type="device">'
               '<diagram id="%s" name="%s">'
               '<mxGraphModel dx="900" dy="700" grid="1" gridSize="10" guides="1" tooltips="1" '
               'connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" '
               'pageHeight="826" math="0" shadow="0"><root>'
               '<mxCell id="0"/><mxCell id="1" parent="0"/>%s'
               '</root></mxGraphModel></diagram></mxfile>'
               % (fname.replace(".drawio", ""), escape(self.name), "".join(self.cells)))
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            f.write(xml)
        print("saved", fname)


# ============ 图 2-1 系统总体架构 ============
d = D("图2-1 系统总体架构")
cli = d.box("Client 客户端\n（不知道谁是 Leader，逐个节点尝试，收到 NotLeader 就换下一个）",
            30, 40, 250, 70, GRAY, fs=11)
bus = d.box("Network 内存消息总线\n（按当前配置决定：丢失 / 延迟 / 分区阻断 / 节点下线）",
            330, 40, 780, 70, "#fff2cc;strokeColor=#d6b656;", fs=12, bold=True)
d.arrow(cli, bus, "put / get / delete", both=True, fs=10)
xs = [30, 260, 490, 720, 950]
roles = ["N0（Leader）", "N1（Follower）", "N2（Follower）", "N3（Follower）", "N4（Follower）"]
for i, x in enumerate(xs):
    nid = d.box(roles[i], x, 190, 190, 190, BLUE, fs=11, bold=True)
    d.box("Raft 状态\nterm / role / log / commit", x + 10, 225, 170, 40, WHITE, fs=9)
    d.box("KV 状态机\n（已应用的键值）", x + 10, 272, 170, 36, WHITE, fs=9)
    d.box("WAL + 快照文件", x + 10, 315, 170, 34, ORANGE, fs=9)
    d.arrow(bus, nid, "", color="#999999")
d.text("每个节点独占 data/node0 … data/node4 目录；节点之间不互相调用方法，所有消息都经总线投递。",
       30, 405, 1080, 24, fs=11)
d.text("故障是被“配置”出来的，不是被“制造”出来的——这是全部破坏实验能够复现的前提。",
       30, 430, 1080, 24, fs=11, color="#666666")
d.save("fig2-1_系统架构.drawio")

# ============ 图 2-2 正常写入路径时序 ============
d = D("图2-2 正常写入路径时序")
lanes = [("Client", 60), ("Leader", 380), ("Follower 1", 700), ("Follower 2", 980)]
box_ids = {}
for name, x in lanes:
    box_ids[name] = d.box(name, x, 40, 150, 45, GRAY if name == "Client" else BLUE, fs=11, bold=True)
    d.line(x + 75, 85, x + 75, 470, dashed=True, color="#b3b3b3")


def msg(a, b, y, label, dashed=False, color="#333333"):
    d.arrow(box_ids[a], box_ids[b], label, dashed=dashed, color=color, fs=10)


msg("Client", "Leader", 130, "① put(k, v)")
d.box("② 追加到本地日志\n   并 fsync", 390, 155, 155, 40, WHITE, fs=9)
d.line(455, 130, 455, 155, color="#333333")
msg("Leader", "Follower 1", 215, "③ AppendEntries(prevIndex, prevTerm, entries)")
msg("Leader", "Follower 2", 250, "③ 同一条消息并发发给全部 Follower")
msg("Follower 1", "Leader", 300, "④ 校验通过，追加并回 matchIndex", dashed=True, color="#82b366")
msg("Follower 2", "Leader", 330, "④", dashed=True, color="#82b366")
d.box("⑤ matchIndex + 自己 ≥ 3/5\n   → commit_index 前移\n   → 应用到 KV 状态机", 385, 355, 170, 55, GREEN, fs=9)
msg("Leader", "Client", 440, "⑥ ok（成功发生在多数派落盘之后）", dashed=True, color="#b85450")
d.text("失败分支：⑤ 之前 Leader 崩溃或超时 → 客户端收到 Timeout；该条目未被多数派确认，不计入“已确认写入”。",
       30, 490, 1080, 26, fs=10, color="#8a2f2f")
d.save("fig2-2_写入时序.drawio")

# ============ 图 2-3 重新选举时序 ============
d = D("图2-3 Leader失效重新选举时序")
lanes = [("L0 旧 Leader", 60), ("N1", 330), ("N2", 600), ("N3", 860), ("N4", 1000)]
ids = {}
for name, x in lanes:
    color = RED if "L0" in name else BLUE
    ids[name] = d.box(name, x, 40, 140, 45, color, fs=10, bold=True)
    if x + 70 <= 1160:
        d.line(x + 70, 85, x + 70, 520, dashed=True, color="#b3b3b3")
d.box("t0  进程被杀\n（心跳中断）", 45, 105, 140, 45, RED, fs=9)
d.arrow(ids["N1"], ids["N2"], "t1  选举超时（0.25–0.50 s 随机）\n→ term+1，转 candidate", dashed=True, fs=9)
d.arrow(ids["N1"], ids["N3"], "t1'  RequestVote(term, lastLogIndex, lastLogTerm)", dashed=True, fs=9)
d.arrow(ids["N1"], ids["N4"], "", dashed=True)
d.arrow(ids["N2"], ids["N1"], "投票条件：本任期未投票 且 候选日志不比自己旧", dashed=True, color="#82b366", fs=9)
d.arrow(ids["N3"], ids["N1"], "", dashed=True, color="#82b366")
d.arrow(ids["N4"], ids["N1"], "", dashed=True, color="#82b366")
d.box("拿到 3 票\n→ 成为新 Leader（term+1）", 290, 400, 200, 50, GREEN, fs=10, bold=True)
d.text("随后立刻广播一条空条目：Raft 不允许直接提交旧任期的条目，必须用当前任期的新条目把 commit_index\n"
       "推过旧尾巴，旧 Leader 留下的悬空条目才真正被提交或被覆盖。", 45, 460, 1090, 34, fs=10)
d.text("判定口径：t0 → 新 Leader 可服务 的间隔即“重新选举耗时”，E1 实测 0.368 s（判定线 3 s）。",
       45, 500, 1090, 24, fs=10, color="#666666")
d.save("fig2-3_选举时序.drawio")

# ============ 图 3-1 日志下标与快照 ============
d = D("图3-1 日志下标与快照")
d.text("压缩前：base_index = 0，内存里压着 702 条日志，复活一个落后节点要逐条补齐", 40, 30, 1000, 24, fs=11)
for i in range(6):
    d.box(str(i + 1), 40 + i * 90, 65, 80, 45, BLUE, fs=10)
d.box("……", 580, 65, 80, 45, GRAY, fs=12)
d.box("702", 760, 65, 80, 45, BLUE, fs=10)
d.text("base_index = 0 → 逻辑下标 = 0 + 偏移", 870, 65, 260, 45, fs=10, color="#666666")

d.text("压缩后：last_applied = 700 之前的部分压成快照，内存只剩 1 条", 40, 160, 1000, 24, fs=11)
d.box("snapshot\nindex = 700\nterm = 7", 40, 195, 170, 80, ORANGE, fs=10, bold=True)
d.box("log[0]\n快照哨兵：只提供 term\n用于 prevLogTerm 校验，不参与复制", 240, 195, 250, 80, GRAY, fs=9)
d.box("701", 510, 195, 90, 80, BLUE, fs=12)
d.text("base_index = 700 → 逻辑下标 = 700 + 偏移", 630, 195, 380, 40, fs=10, color="#666666")
d.text("落后节点需要补的下标 ≤ base_index 时，Leader 改发 InstallSnapshot，直接传整份状态机快照。",
       40, 300, 1080, 26, fs=10, color="#8a2f2f")
d.save("fig3-1_日志与快照.drawio")

# ============ 图 4-1 破坏实验拓扑 ============
d = D("图4-1 破坏实验拓扑")
pos = {"N0": (120, 150), "N1": (390, 90), "N2": (390, 260), "N3": (800, 90), "N4": (800, 260)}
ids = {}
for n, (x, y) in pos.items():
    ids[n] = d.box(n, x, y, 110, 70, RED if n == "N0" else BLUE, fs=13, bold=True)
d.arrow(ids["N0"], ids["N1"], "")
d.arrow(ids["N0"], ids["N2"], "")
d.arrow(ids["N1"], ids["N3"], "")
d.arrow(ids["N2"], ids["N4"], "")
d.arrow(ids["N1"], ids["N2"], "", dashed=True, color="#999999")
d.arrow(ids["N3"], ids["N4"], "", dashed=True, color="#999999")
d.line(660, 60, 660, 350, dashed=True, color="#b85450")
d.text("E2 分割线：{N0, N1, N2}  |  {N3, N4}", 430, 30, 460, 24, fs=10, color="#8a2f2f")
d.text("E1 注入点：kill N0", 30, 175, 160, 24, fs=10, color="#8a2f2f")
d.text("多数派 3 台（仍可写的为一侧）", 100, 330, 320, 24, fs=10, color="#2e6b3a")
d.text("少数派 2 台（写请求被 NotLeader 拒绝）", 700, 330, 380, 24, fs=10, color="#8a2f2f")
d.text("注入接口：net.set_drop(a, b, p) / net.set_delay(a, b, ms) / net.block({...}) / net.heal() / node.stop() + start()",
       40, 390, 1090, 24, fs=10, color="#333333")
d.save("fig4-1_实验拓扑.drawio")

print("全部完成 →", OUT)