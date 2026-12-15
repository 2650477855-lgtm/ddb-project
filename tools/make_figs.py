# -*- coding: utf-8 -*-
"""生成报告用图，输出到 report_figs/。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "report_figs")
os.makedirs(OUT, exist_ok=True)


def box(ax, x, y, w, h, text, fc="#eef3fa", ec="#4b6fa5", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
                                linewidth=1.1, facecolor=fc, edgecolor=ec, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", zorder=4, linespacing=1.5)


def arrow(ax, p1, p2, ls="-", color="#333333"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=11, linewidth=1.0,
                                 linestyle=ls, color=color, zorder=2, shrinkA=0, shrinkB=0))


def label(ax, x, y, text, ha="left", fs=8, color="#222222"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=color, zorder=5,
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", p)


# ---------- 图 2-1 总体架构 ----------
fig, ax = canvas(9.6, 5.0)
ax.add_patch(Rectangle((0.03, 0.16), 0.94, 0.69, fill=False, ec="#aaaaaa", ls="--", lw=1))
ax.text(0.045, 0.885, "单进程内 5 个 RaftNode 线程（默认 N=5）", fontsize=9, color="#555555")

box(ax, 0.06, 0.52, 0.12, 0.16, "Client\n自动寻主 + 重试", fc="#fdf3e3", ec="#c98a2b", fs=8.5)
box(ax, 0.24, 0.20, 0.68, 0.09, "Network 内存消息总线：丢失 / 延迟 / 分区 / 节点下线 均可注入",
    fc="#f2f2f2", ec="#777777", fs=9)

for i in range(5):
    x = 0.245 + i * 0.135
    box(ax, x, 0.33, 0.12, 0.46, "", fc="#eef3fa", ec="#4b6fa5")
    ax.text(x + 0.06, 0.745, "N%d" % i, ha="center", va="center", fontsize=9, fontweight="bold")
    ax.text(x + 0.06, 0.705, "Leader" if i == 0 else "Follower", ha="center", va="center",
            fontsize=7.5, color="#3b5f8a")
    box(ax, x + 0.008, 0.575, 0.104, 0.10, "Raft\n状态机", fc="white", ec="#7f9dc4", fs=7)
    box(ax, x + 0.008, 0.455, 0.104, 0.10, "KV\n状态机", fc="white", ec="#7f9dc4", fs=7)
    box(ax, x + 0.008, 0.345, 0.104, 0.09, "WAL\n+快照", fc="white", ec="#7f9dc4", fs=7)

arrow(ax, (0.18, 0.615), (0.245, 0.615))
arrow(ax, (0.12, 0.52), (0.12, 0.29))
arrow(ax, (0.12, 0.29), (0.245, 0.245))
ax.text(0.02, 0.10, "Client 只与总线交互；总线决定哪条消息真的送达哪个节点",
        fontsize=8, color="#555555")
ax.text(0.02, 0.045, "持久化落在各节点自己的 data/nodeN 目录：一条追加写 WAL + 一份快照文件",
        fontsize=8, color="#555555")
save(fig, "fig2_1_arch.png")

# ---------- 图 2-2 正常写路径 ----------
fig, ax = canvas(9.6, 5.2)
lanes = {"Client": 0.14, "Leader": 0.40, "F1": 0.64, "F2": 0.86}
names = {"Client": "Client", "Leader": "Leader (node0)", "F1": "Follower (node1)", "F2": "Follower (node2)"}
for k, x in lanes.items():
    box(ax, x - 0.075, 0.90, 0.15, 0.075, names[k], fc="#eef3fa", ec="#4b6fa5", fs=8, bold=True)
    ax.plot([x, x], [0.10, 0.90], ls=":", color="#bbbbbb", lw=0.9, zorder=1)

arrow(ax, (lanes["Client"], 0.88), (lanes["Leader"], 0.82))
label(ax, (lanes["Client"] + lanes["Leader"]) / 2 - 0.03, 0.855, "① put(k, v)", fs=8, ha="center")

arrow(ax, (lanes["Leader"] + 0.004, 0.78), (lanes["F1"], 0.745))
label(ax, (lanes["Leader"] + lanes["F1"]) / 2, 0.785, "② AppendEntries(prevIndex, prevTerm, entries)", fs=7.8, ha="center")
arrow(ax, (lanes["Leader"] + 0.004, 0.72), (lanes["F2"], 0.685))
label(ax, (lanes["Leader"] + lanes["F2"]) / 2, 0.70, "② 同一条消息并发发给全部 Follower", fs=7.8, ha="center")

arrow(ax, (lanes["F1"], 0.645), (lanes["Leader"] + 0.004, 0.605))
label(ax, (lanes["Leader"] + lanes["F1"]) / 2, 0.645, "③ ACK(matchIndex)", fs=7.8, ha="center")
arrow(ax, (lanes["F2"], 0.585), (lanes["Leader"] + 0.004, 0.555))
label(ax, (lanes["Leader"] + lanes["F2"]) / 2, 0.575, "③ ACK(matchIndex)", fs=7.8, ha="center")

ax.add_patch(FancyBboxPatch((lanes["Leader"] - 0.10, 0.42), 0.28, 0.11,
                            boxstyle="round,pad=0.01", fc="#fdf3e3", ec="#c98a2b", lw=1, zorder=3))
ax.text(lanes["Leader"] + 0.04, 0.475, "④ 已复制数 + 自己 ≥ 3/5\n    → commit_index 前移\n    → 应用到 KV 状态机",
        fontsize=7.8, va="center", ha="center", zorder=4)

arrow(ax, (lanes["Leader"], 0.36), (lanes["Client"], 0.30))
label(ax, (lanes["Client"] + lanes["Leader"]) / 2, 0.335, "⑤ 返回成功", fs=7.8, ha="center")

ax.text(0.05, 0.055, "失败分支：④ 之前 Leader 崩溃或超时 → 客户端收 Timeout；该条目未被多数派确认，\n"
                     "新 Leader 用 prevIndex 校验把它们覆盖掉，不会泄漏成“已确认写入”。",
        fontsize=8, color="#8a2f2f")
save(fig, "fig2_2_write_seq.png")

# ---------- 图 2-3 选举时序 ----------
fig, ax = canvas(9.6, 5.4)
lanes = {"L0": 0.10, "N1": 0.33, "N2": 0.55, "N3": 0.74, "N4": 0.90}
names = {"L0": "node0\n旧 Leader", "N1": "node1", "N2": "node2", "N3": "node3", "N4": "node4"}
for k, x in lanes.items():
    box(ax, x - 0.065, 0.90, 0.13, 0.07, names[k], fc="#eef3fa", ec="#4b6fa5", fs=8, bold=True)
    ax.plot([x, x], [0.10, 0.90], ls=":", color="#bbbbbb", lw=0.9, zorder=1)

ax.add_patch(Rectangle((lanes["L0"] - 0.024, 0.70), 0.048, 0.05, fc="#f3c9c9", ec="#b04a4a", lw=0.9, zorder=3))
ax.text(lanes["L0"] + 0.042, 0.725, "t0  进程被杀\n（心跳中断）", fontsize=7.6, va="center", color="#8a2f2f")

arrow(ax, (lanes["N1"] + 0.004, 0.735), (lanes["N2"], 0.70))
arrow(ax, (lanes["N1"] + 0.004, 0.735), (lanes["N3"], 0.675))
arrow(ax, (lanes["N1"] + 0.004, 0.735), (lanes["N4"], 0.65))
label(ax, lanes["N1"] + 0.015, 0.815, "t1  选举超时(0.25–0.50 s 随机) → 转 candidate，term+1", fs=7.6)
label(ax, lanes["N1"] + 0.015, 0.782, "t1'  RequestVote(term, lastLogIndex, lastLogTerm)", fs=7.6)

arrow(ax, (lanes["N2"], 0.58), (lanes["N1"] + 0.004, 0.545))
arrow(ax, (lanes["N3"], 0.555), (lanes["N1"] + 0.004, 0.52))
label(ax, (lanes["N1"] + lanes["N2"]) / 2, 0.60, "t2  granted（日志不落后于候选人）", fs=7.6, ha="center")

arrow(ax, (lanes["N1"], 0.46), (lanes["N2"], 0.405))
label(ax, (lanes["N1"] + lanes["N2"]) / 2, 0.455, "t3  得票 3/5 → Leader，立即广播空条目", fs=7.6, ha="center")

ax.text(0.03, 0.27, "空条目把 commit_index 推过旧任期的尾巴：旧 Leader 遗留的未提交条目\n才真正被提交或被覆盖——这是 Raft 不允许直接提交旧任期条目的要求。",
        fontsize=7.8, color="#1f4e79", va="center")
ax.text(0.03, 0.10, "判定口径：t0 → 新 Leader 可服务 的间隔即“重新选举耗时”，E1 实测 0.368 s。",
        fontsize=8, color="#8a2f2f", va="center")
save(fig, "fig2_3_election_seq.png")

# ---------- 图 3-1 日志下标与快照 ----------
fig, ax = canvas(9.4, 3.2)
ax.text(0.02, 0.88, "压缩前：base_index = 0，内存中 702 条", fontsize=9)
for i in range(6):
    box(ax, 0.03 + i * 0.085, 0.64, 0.078, 0.14, "%d" % (i + 1), fc="#eef3fa", ec="#4b6fa5", fs=8)
ax.text(0.55, 0.71, "……  一直到 702", fontsize=8)

ax.text(0.02, 0.52, "压缩后：把 last_applied = 700 之前的部分压成快照，内存只剩 1 条", fontsize=9)
box(ax, 0.03, 0.28, 0.17, 0.14, "snapshot\nindex=700", fc="#fdf3e3", ec="#c98a2b", fs=7.5)
box(ax, 0.212, 0.28, 0.078, 0.14, "701", fc="#eef3fa", ec="#4b6fa5", fs=8)
ax.text(0.30, 0.34, "base_index = 700 → 逻辑下标 = 700 + 偏移", fontsize=8, color="#555555")
ax.text(0.03, 0.17, "log[0] 是快照哨兵：只提供 term 用于 prevLogTerm 校验，不参与复制。", fontsize=8, color="#555555")
ax.text(0.03, 0.06, "落后节点需要的下标 ≤ base_index 时，改发 InstallSnapshot 传输整份状态机。",
        fontsize=8, color="#8a2f2f")
save(fig, "fig3_1_log_index.png")

# ---------- 图 4-1 破坏实验拓扑 ----------
fig, ax = canvas(9.0, 4.2)
pos = {"N0": (0.14, 0.62), "N1": (0.33, 0.82), "N2": (0.42, 0.50),
       "N3": (0.72, 0.76), "N4": (0.80, 0.44)}
for a, b in [("N0", "N1"), ("N1", "N2"), ("N0", "N2"), ("N0", "N3"), ("N3", "N4"), ("N2", "N4"), ("N1", "N4")]:
    ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color="#999999", lw=0.9, zorder=1)
for k, (x, y) in pos.items():
    fc = "#dcebd3" if k == "N0" else "#eef3fa"
    box(ax, x - 0.055, y - 0.045, 0.11, 0.09, k, fc=fc, ec="#4b6fa5", fs=10, bold=True)

ax.plot([0.575, 0.575], [0.14, 0.92], ls="--", color="#b04a4a", lw=1.4, zorder=0)
ax.text(0.585, 0.90, "E2 分割线：{N0,N1,N2} | {N3,N4}", fontsize=8.5, color="#8a2f2f")
ax.text(0.045, 0.90, "E1 注入点：N0", fontsize=8.5, color="#8a2f2f")
ax.text(0.13, 0.44, "多数派 3 台", fontsize=8, color="#2e6b3a")
ax.text(0.63, 0.30, "少数派 2 台", fontsize=8, color="#8a2f2f")
ax.text(0.03, 0.05, "注入接口：net.set_drop(a, b, p) / net.set_delay(a, b, ms) / net.block({...}) / net.heal() / node.stop() + start()",
        fontsize=7.6, color="#555555")
save(fig, "fig4_1_topo.png")

# ---------- 图 4-2 批量提交对比 ----------
fig, ax = plt.subplots(figsize=(8.0, 3.5))
labels = ["并发 8\nN = 5", "并发 32\nN = 5", "并发 64\nN = 5"]
nob = [284.8, 469.3, 485.2]
bch = [287.1, 647.2, 945.9]
x = range(len(labels))
b1 = ax.bar([i - 0.2 for i in x], nob, 0.38, label="关闭批量提交", color="#a9bdd8")
b2 = ax.bar([i + 0.2 for i in x], bch, 0.38, label="开启批量提交", color="#3b6ea5")
for bars in (b1, b2):
    for r in bars:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 10, "%.0f" % r.get_height(),
                ha="center", fontsize=8)
ax.set_xticks(list(x))
ax.set_xticklabels(labels, fontsize=8.5)
ax.set_ylabel("吞吐（ops/s）", fontsize=9)
ax.set_ylim(0, 1150)
ax.set_title("批量提交前后的写入吞吐（每客户端 40 次写，种子 20261026）", fontsize=9.5)
ax.legend(fontsize=8.5, frameon=False, loc="upper left")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig4_2_batch.png")

# ---------- 图 4-3 快照对比 ----------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 3.3))
a1.bar(["不压缩", "压缩"], [702, 1], color=["#a9bdd8", "#3b6ea5"], width=0.5)
for i, v in enumerate([702, 1]):
    a1.text(i, v + 14, str(v), ha="center", fontsize=9)
a1.set_title("Leader 内存中的日志条数", fontsize=9.5)
a1.set_ylim(0, 830)
a1.spines[["top", "right"]].set_visible(False)

a2.bar(["不压缩", "压缩"], [0.891, 0.255], color=["#a9bdd8", "#3b6ea5"], width=0.5)
for i, v in enumerate([0.891, 0.255]):
    a2.text(i, v + 0.02, "%.3f s" % v, ha="center", fontsize=9)
a2.set_title("落后节点复活后追平耗时", fontsize=9.5)
a2.set_ylim(0, 1.30)
a2.spines[["top", "right"]].set_visible(False)
save(fig, "fig4_3_snapshot.png")