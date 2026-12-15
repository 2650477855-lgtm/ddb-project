# -*- coding: utf-8 -*-
"""按“文献风”重画：白底、细黑框、虚线分组框、小字号、无填充。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["SimSun", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

LW, FS, LFS = 0.75, 6.8, 6.2
OUT = r"D:\分布式数据\ddb-project\report_figs\%s"


def new(w=6.6, h=4.4):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, t, fs=FS, bold=False):
    ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor="black", lw=LW, zorder=3))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", linespacing=1.5, zorder=4)


def group(ax, x, y, w, h, title):
    ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor="black", lw=LW,
                           ls=(0, (4, 3)), zorder=1))
    ax.text(x + 0.006, y + h - 0.012, title, ha="left", va="center", fontsize=LFS, zorder=2)


def arr(ax, p1, p2, t="", both=False, dashed=False, fs=LFS, dx=0, dy=0.012):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=7, lw=LW, color="black", shrinkA=0, shrinkB=0,
                                 linestyle=(0, (4, 3)) if dashed else "-", zorder=2))
    if t:
        ax.text((p1[0] + p2[0]) / 2 + dx, (p1[1] + p2[1]) / 2 + dy, t, ha="center", va="center",
                fontsize=fs, zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))


def note(ax, x, y, t, fs=LFS):
    ax.text(x, y, t, ha="left", va="center", fontsize=fs, linespacing=1.6)


# ================= 图 2-1 系统总体架构 =================
fig, ax = new(6.8, 4.5)
group(ax, 0.30, 0.845, 0.40, 0.125, "客户端侧")
box(ax, 0.335, 0.855, 0.33, 0.085, "Client 客户端\n（不知道谁是 Leader，逐个节点尝试）")
arr(ax, (0.50, 0.848), (0.50, 0.795), "put / get", both=True, dx=0.06, dy=0.006)
box(ax, 0.06, 0.700, 0.88, 0.090,
    "Network 内存消息总线（丢失 / 延迟 / 分区阻断 / 节点下线，均由配置决定）")
group(ax, 0.035, 0.095, 0.93, 0.560, "单进程内复制组：5 个 RaftNode 线程，各自独占 data/nodeN 目录")
xs = [0.055, 0.235, 0.415, 0.595, 0.775]
roles = ["N0｜Leader", "N1｜Follower", "N2｜Follower", "N3｜Follower", "N4｜Follower"]
for x, r in zip(xs, roles):
    ax.add_patch(Rectangle((x, 0.125), 0.165, 0.455, facecolor="white", edgecolor="black",
                           lw=LW, zorder=3))
    ax.text(x + 0.0825, 0.545, r, ha="center", va="center", fontsize=LFS, fontweight="bold", zorder=4)
    box(ax, x + 0.008, 0.395, 0.149, 0.095, "Raft 状态\nterm / role / log")
    box(ax, x + 0.008, 0.265, 0.149, 0.095, "KV 状态机\n（已应用键值）")
    box(ax, x + 0.008, 0.135, 0.149, 0.095, "WAL + 快照\n（磁盘）")
    arr(ax, (x + 0.0825, 0.698), (x + 0.0825, 0.582), dashed=True)
note(ax, 0.035, 0.058, "说明：节点之间不互相调用方法，消息一律投递给总线；总线是测试替身，不在生产路径上。")
note(ax, 0.035, 0.022, "故障由配置注入而非代码制造，这是 E1/E2 可复现的前提。")
fig.savefig(OUT % "fig2_1_arch_plain.png", dpi=300, bbox_inches="tight", facecolor="white")

# ================= 图 2-2 正常写入路径时序 =================
fig, ax = new(6.8, 4.6)
lanes = [("Client", 0.13), ("Leader", 0.38), ("Follower 1", 0.63), ("Follower 2", 0.84)]
for name, x in lanes:
    box(ax, x - 0.075, 0.895, 0.15, 0.055, name, bold=True)
    ax.add_patch(Rectangle((x, 0.20), 0.0, 0.695, facecolor="none", edgecolor="black",
                           lw=LW, ls=(0, (3, 3)), zorder=1))
X = {n: x for n, x in lanes}
arr(ax, (X["Client"], 0.83), (X["Leader"], 0.83), "① put(k, v)")
box(ax, X["Leader"] - 0.085, 0.755, 0.17, 0.055, "② 追加本地日志 + fsync")
arr(ax, (X["Leader"], 0.755), (X["Leader"], 0.81))
arr(ax, (X["Leader"], 0.70), (X["Follower 1"], 0.70), "③ AppendEntries(prevIndex, prevTerm, entries)")
arr(ax, (X["Leader"], 0.635), (X["Follower 2"], 0.635), "③ 同一条消息并发发给全部 Follower")
arr(ax, (X["Follower 1"], 0.545), (X["Leader"], 0.545), "④ 校验 prev 通过 → 追加 → 回 matchIndex", dashed=True)
arr(ax, (X["Follower 2"], 0.475), (X["Leader"], 0.475), "④", dashed=True)
box(ax, X["Leader"] - 0.10, 0.375, 0.20, 0.070,
    "⑤ matchIndex + 自己 ≥ 3/5\n→ commit_index 前移 → 应用 KV")
arr(ax, (X["Leader"], 0.375), (X["Leader"], 0.44))
arr(ax, (X["Leader"], 0.30), (X["Client"], 0.30), "⑥ ok（多数派落盘之后才回）")
group(ax, 0.035, 0.045, 0.93, 0.115, "失败分支")
note(ax, 0.05, 0.090, "⑤ 之前 Leader 崩溃或超时 → 客户端收 Timeout；该条目未被多数派确认，不计入“已确认写入”，")
note(ax, 0.05, 0.058, "所以崩溃后重读不会出现它，也不构成丢失。")
fig.savefig(OUT % "fig2_2_write_seq_plain.png", dpi=300, bbox_inches="tight", facecolor="white")

# ================= 图 2-3 重新选举时序 =================
fig, ax = new(6.8, 4.6)
lanes = [("L0 旧 Leader", 0.09), ("N1", 0.32), ("N2", 0.53), ("N3", 0.72), ("N4", 0.90)]
for name, x in lanes:
    box(ax, x - 0.072, 0.895, 0.144, 0.055, name, bold=True)
    ax.add_patch(Rectangle((x, 0.16), 0.0, 0.735, facecolor="none", edgecolor="black",
                           lw=LW, ls=(0, (3, 3)), zorder=1))
X = {n: x for n, x in lanes}
box(ax, X["L0 旧 Leader"] - 0.075, 0.80, 0.15, 0.055, "t0 进程被杀\n（心跳中断）")
arr(ax, (X["N1"], 0.715), (X["N2"], 0.715), "t1 选举超时（0.25–0.50 s 随机）→ term+1，转 candidate", dashed=True)
arr(ax, (X["N1"], 0.655), (X["N3"], 0.655), "t1′ RequestVote(term, lastLogIndex, lastLogTerm)", dashed=True)
arr(ax, (X["N1"], 0.60), (X["N4"], 0.60), "", dashed=True)
arr(ax, (X["N2"], 0.525), (X["N1"], 0.525), "投票：本任期未投票 且 候选日志不比自己旧", dashed=True)
arr(ax, (X["N3"], 0.475), (X["N1"], 0.475), "", dashed=True)
arr(ax, (X["N4"], 0.425), (X["N1"], 0.425), "", dashed=True)
box(ax, X["N1"] - 0.095, 0.325, 0.19, 0.065, "拿到 3 票\n→ 成为新 Leader（term+1）")
arr(ax, (X["N1"], 0.325), (X["N1"], 0.41))
group(ax, 0.035, 0.045, 0.93, 0.125, "空条目的作用")
note(ax, 0.05, 0.095, "新 Leader 上任先广播一条空条目：Raft 不允许直接提交旧任期的条目，必须用当前任期的条目")
note(ax, 0.05, 0.062, "把 commit_index 推过旧尾巴，旧 Leader 留下的悬空条目才被提交或被覆盖。")
fig.savefig(OUT % "fig2_3_election_seq_plain.png", dpi=300, bbox_inches="tight", facecolor="white")

# ================= 图 4-1 破坏实验拓扑 =================
fig, ax = new(6.8, 4.3)
pos = {"N0": (0.10, 0.60), "N1": (0.36, 0.72), "N2": (0.36, 0.46),
       "N3": (0.70, 0.72), "N4": (0.70, 0.46)}
W, H = 0.13, 0.10
for n, (x, y) in pos.items():
    box(ax, x, y, W, H, "%s\n%s" % (n, "Leader" if n == "N0" else "Follower"), bold=False)
    globals().setdefault("_c", {})
for a, b in [("N0", "N1"), ("N0", "N2"), ("N1", "N3"), ("N2", "N4")]:
    ax.add_patch(FancyArrowPatch((pos[a][0] + W, pos[a][1] + H / 2),
                                 (pos[b][0], pos[b][1] + H / 2), arrowstyle="-|>",
                                 mutation_scale=7, lw=LW, color="black", zorder=2))
ax.add_patch(Rectangle((0.555, 0.40), 0.0, 0.52, facecolor="none", edgecolor="black",
                       lw=LW, ls=(0, (4, 3)), zorder=1))
note(ax, 0.575, 0.885, "E2 分割线：{N0, N1, N2} | {N3, N4}")
note(ax, 0.10, 0.855, "① kill N0（E1）", 6.0)
note(ax, 0.36, 0.845, "③ 落后 101 条后复活（E3）", 6.0)
note(ax, 0.72, 0.845, "⑤ bench 持续写入（E4）", 6.0)
group(ax, 0.035, 0.055, 0.93, 0.255, "注入点与对应实验")
note(ax, 0.05, 0.245, "① cluster.kill(leader) → 观察重新选举耗时与 200 条已确认写入是否可读（E1）")
note(ax, 0.05, 0.205, "② net.block({0,1,2}) → 少数派写请求是否被拒、原 Leader 是否退位、恢复后是否收敛（E2）")
note(ax, 0.05, 0.165, "③ node.stop() 后 start() → 内存日志条数与追平耗时（E3，阈值 100 触发快照）")
note(ax, 0.05, 0.125, "④ bench.py 持续压测 → 吞吐与 p50/p95/p99 延迟（E4，批量提交开/关两组）")
note(ax, 0.05, 0.085, "边界：只模拟消息丢失、延迟、分区与进程被杀，不模拟断电、磁盘坏道与拜占庭故障。")
fig.savefig(OUT % "fig4_1_topo_plain.png", dpi=300, bbox_inches="tight", facecolor="white")
print("done")