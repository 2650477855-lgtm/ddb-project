# -*- coding: utf-8 -*-
"""Word 基本形状风格（纯黑白、无填充、虚线分组、圆柱体存储）的 5 张示意图。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Ellipse

plt.rcParams["font.sans-serif"] = ["SimSun", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"D:\分布式数据\ddb-project\report_figs\style"
os.makedirs(OUT, exist_ok=True)
LW = 0.9
FS = 7.0


def new(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fs=FS):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec="black", lw=LW))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.7)


def group(ax, x, y, w, h, title, fs=FS):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec="black", lw=0.7, ls=(0, (4, 3))))
    ax.text(x + 0.012, y + h - 0.024, title, ha="left", va="center", fontsize=fs)


def cyl(ax, x, y, w, h, text, fs=5.6):
    rx, ry = w / 2, h * 0.15
    ax.plot([x, x], [y + ry, y + h - ry], color="black", lw=LW)
    ax.plot([x + w, x + w], [y + ry, y + h - ry], color="black", lw=LW)
    ax.add_patch(Ellipse((x + rx, y + h - ry), w, 2 * ry, fill=False, ec="black", lw=LW))
    ax.add_patch(Ellipse((x + rx, y + ry), w, 2 * ry, fill=False, ec="black", lw=LW))
    ax.text(x + rx, y + h * 0.42, text, ha="center", va="center", fontsize=fs, linespacing=1.5)


def arr(ax, p1, p2, label="", ls="-", fs=FS, above=0.012, ha="center", lx=None):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=8, lw=LW,
                                 color="black", linestyle=ls, shrinkA=0, shrinkB=0))
    if label:
        mx = (p1[0] + p2[0]) / 2 if lx is None else lx
        my = max(p1[1], p2[1]) if abs(p1[1] - p2[1]) < 1e-6 else (p1[1] + p2[1]) / 2
        ax.text(mx, my + above, label, ha=ha, va="bottom", fontsize=fs, linespacing=1.6)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ================= 图 2-1 系统总体架构 =================
fig, ax = new(8.4, 5.8)
box(ax, 0.30, 0.855, 0.40, 0.085, "客户端 Client（run.py / 实验脚本）", fs=7)
arr(ax, (0.50, 0.853), (0.50, 0.665))
group(ax, 0.02, 0.075, 0.96, 0.585, "单进程内 5 个 RaftNode 线程（每个节点一个线程，独占 data/nodeN 目录）")
box(ax, 0.11, 0.555, 0.78, 0.045,
    "Network 内存消息总线（丢失 / 延迟 / 分区 / 节点下线 均可注入）", fs=6.3)
names = [("N0", "leader"), ("N1", "follower"), ("N2", "follower"), ("N3", "follower"), ("N4", "follower")]
xs = [0.035, 0.225, 0.415, 0.605, 0.795]
for i, x in enumerate(xs):
    box(ax, x, 0.305, 0.17, 0.19, "%s\n%s\nraft.py" % names[i], fs=6.6)
    cyl(ax, x + 0.012, 0.125, 0.146, 0.115, "node%d / wal.jsonl" % i, fs=4.6)
    arr(ax, (x + 0.085, 0.553), (x + 0.085, 0.497), ls="--")
    arr(ax, (x + 0.085, 0.303), (x + 0.085, 0.242))
ax.text(0.02, 0.045, "说明：节点之间不直接调用方法，所有消息都投递到总线，是否送达由注入配置决定。",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.012, "持久化落在各节点自己的 data/nodeN 目录：一条追加写 WAL + 一份快照文件。",
        fontsize=6.2, color="#222222")
save(fig, "s2-1.png")

# ================= 图 2-2 正常写入路径时序 =================
fig, ax = new(9.2, 6.2)
cen = {"cli": 0.115, "ldr": 0.375, "fol": 0.635, "wal": 0.885}
for k, label in [("cli", "客户端\nClient"), ("ldr", "Leader\nraft.py"),
                 ("fol", "Follower\nraft.py"), ("wal", "WAL\nwal.jsonl")]:
    box(ax, cen[k] - 0.078, 0.895, 0.156, 0.075, label, fs=6.8)
    ax.plot([cen[k], cen[k]], [0.36, 0.893], color="black", lw=0.7, ls=(0, (3, 3)))

arr(ax, (cen["cli"], 0.830), (cen["ldr"], 0.830), "① put(k, v)", fs=6.4)
arr(ax, (cen["ldr"], 0.765), (cen["wal"], 0.765), "② append + fsync", fs=6.4, lx=0.52)
arr(ax, (cen["ldr"], 0.700), (cen["fol"], 0.700), "③ AppendEntries\n（prevIndex, prevTerm, entries）", fs=6.2)
arr(ax, (cen["fol"], 0.615), (cen["ldr"], 0.615), "④ prevTerm 校验通过，回 matchIndex", fs=6.2)
box(ax, 0.402, 0.487, 0.210, 0.092, "⑤ matchIndex + 自己 ≥ 3/5\n→ commit_index 前移\n→ 应用到 KV", fs=5.8)
ax.plot([cen["ldr"], cen["ldr"]], [0.612, 0.575], color="black", lw=LW)
ax.plot([cen["ldr"], 0.402], [0.575, 0.575], color="black", lw=LW)
arr(ax, (cen["ldr"], 0.435), (cen["cli"], 0.435), "⑥ ok（多数派落盘之后才回）", fs=6.4)
ax.text(0.02, 0.255, "失败分支：⑤ 之前 Leader 崩溃或超时 → 客户端收 Timeout；该条目未被多数派确认，不计入已确认写入。",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.215, "关键点：返回成功发生在“多数派落盘”之后，而不是“Leader 自己写完”之后。",
        fontsize=6.2, color="#222222")
save(fig, "s2-2.png")

# ================= 图 2-3 重新选举时序 =================
fig, ax = new(9.2, 6.0)
cen = {"l0": 0.095, "n1": 0.330, "n2": 0.560, "others": 0.815}
box(ax, cen["l0"] - 0.075, 0.895, 0.150, 0.075, "L0\n旧 Leader", fs=6.8)
box(ax, cen["n1"] - 0.055, 0.895, 0.110, 0.075, "N1", fs=6.8)
box(ax, cen["n2"] - 0.055, 0.895, 0.110, 0.075, "N2", fs=6.8)
box(ax, cen["others"] - 0.080, 0.895, 0.160, 0.075, "N3 / N4\n（同 N2 处理）", fs=6.4)
for k in cen:
    ax.plot([cen[k], cen[k]], [0.40, 0.893], color="black", lw=0.7, ls=(0, (3, 3)))
ax.text(0.020, 0.800, "t0 进程被杀\n（心跳中断）", fontsize=6.4, ha="left", va="center")
box(ax, 0.342, 0.740, 0.205, 0.070, "t1 选举超时 0.25–0.50 s\nterm+1 → candidate", fs=5.9)
arr(ax, (cen["n1"], 0.640), (cen["n2"], 0.640), "t1'  RequestVote\n（term, lastLogIndex, lastLogTerm）", fs=5.9, ls="--")
arr(ax, (cen["n1"], 0.640), (cen["others"], 0.640), "", ls="--")
arr(ax, (cen["n2"], 0.560), (cen["n1"], 0.560), "投票条件：本任期未投票\n且候选日志不比自己旧", fs=5.9, ls="--")
arr(ax, (cen["others"], 0.560), (cen["n1"], 0.560), "", ls="--")
box(ax, 0.342, 0.440, 0.205, 0.075, "拿到 3 票 → 成为新 Leader\n立刻广播一条空条目", fs=5.9)
ax.text(0.02, 0.290, "空条目的作用：Raft 不允许直接提交旧任期条目，必须用当前任期的一条新条目把 commit_index 推过",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.250, "旧尾巴，旧 Leader 留下的悬空条目才真正被提交或被覆盖。",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.200, "判定口径：t0 → 新 Leader 可服务的间隔即“重新选举耗时”，E1 实测 0.368 s（判定线 3 s）。",
        fontsize=6.2, color="#222222")
save(fig, "s2-3.png")

# ================= 图 3-1 日志下标与快照 =================
fig, ax = new(8.2, 4.4)
group(ax, 0.02, 0.545, 0.96, 0.335, "压缩前：base_index = 0，内存里压着 702 条日志")
for i in range(7):
    box(ax, 0.045 + i * 0.095, 0.600, 0.085, 0.130, str(i + 1) if i < 6 else "…", fs=6.4)
box(ax, 0.725, 0.600, 0.095, 0.130, "702", fs=6.4)
ax.text(0.835, 0.665, "下标 = 偏移", fontsize=6.2, va="center")
group(ax, 0.02, 0.175, 0.96, 0.320, "压缩后：last_applied = 700 之前的部分压成快照")
cyl(ax, 0.045, 0.215, 0.170, 0.165, "snapshot\nindex=700", fs=5.4)
box(ax, 0.245, 0.215, 0.070, 0.160, "log[0]\n哨兵", fs=5.6)
ax.text(0.325, 0.295, "只提供 term 用于 prevLogTerm 校验，不参与复制", fontsize=5.8, va="center")
box(ax, 0.640, 0.215, 0.085, 0.160, "701", fs=6.4)
ax.text(0.740, 0.335, "base_index = 700", fontsize=6.2, va="center")
ax.text(0.02, 0.105, "落后节点需要补的下标 ≤ base_index 时，Leader 改发 InstallSnapshot，直接传整份状态机快照。",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.045, "实测：内存日志 702 → 1 条；落后 101 条的节点追平 0.891 s → 0.255 s。",
        fontsize=6.2, color="#222222")
save(fig, "s3-1.png")

# ================= 图 4-1 破坏实验拓扑与注入点 =================
fig, ax = new(8.0, 5.6)
pos = {"N0": (0.075, 0.600), "N1": (0.370, 0.700), "N2": (0.370, 0.480),
       "N3": (0.700, 0.700), "N4": (0.700, 0.480)}
W, H = 0.155, 0.125
for n, (x, y) in pos.items():
    box(ax, x, y, W, H, "%s\nraft.py" % n, fs=7.0)
arr(ax, (0.230, 0.662), (0.370, 0.762))
arr(ax, (0.230, 0.662), (0.370, 0.542))
arr(ax, (0.525, 0.762), (0.700, 0.762))
arr(ax, (0.525, 0.542), (0.700, 0.542))
ax.plot([0.615, 0.615], [0.430, 0.900], color="black", lw=0.8, ls=(0, (4, 3)))
ax.text(0.330, 0.905, "E2 分割线：{N0, N1, N2} | {N3, N4}", fontsize=6.4, ha="center")
ax.text(0.020, 0.680, "E1\nkill -9", fontsize=6.2, ha="left", va="center")
box(ax, 0.030, 0.230, 0.440, 0.140,
    "注入点与对应实验\n① kill Leader（E1）    ② 分区 block（E2）\n③ 节点 stop/start（E3）  ④ 批量开关（E4）", fs=5.9)
box(ax, 0.520, 0.230, 0.440, 0.140,
    "判定标准\nE1 选举 < 3 s 且 200/200 可读\nE2 少数派被拒、恢复后一致\nE3 日志 702 → 1 且两轮完整", fs=5.9)
ax.text(0.02, 0.120, "注入方式：cluster.kill(leader) / net.block({...}) / net.heal() / node.stop() + start()。",
        fontsize=6.2, color="#222222")
ax.text(0.02, 0.055, "边界：除网络分区与进程崩溃外，不模拟断电、磁盘坏道等故障。",
        fontsize=6.2, color="#222222")
save(fig, "s4-1.png")