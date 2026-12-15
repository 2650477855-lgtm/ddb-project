# -*- coding: utf-8 -*-
"""图 2-1 系统总体架构：论文式（虚线分组 + 竖向方框 + 带标签箭头 + 圆柱体 WAL），无填充。
输出 report_figs/fig2_1_arch.png 与 report_figs/flow/f1_架构.png（同一张图两份文件名）
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, Ellipse

ROOT = r"D:\分布式数据\ddb-project"
OUT1 = os.path.join(ROOT, "report_figs", "fig2_1_arch.png")
OUT2 = os.path.join(ROOT, "report_figs", "flow", "f1_架构.png")

plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["SimSun", "NSimSun", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

LW = 0.9
FS = 6.3
DASH = (0, (4, 3))


def canvas(w, h, top=1.02):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, top)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fs=FS, bold=False, ls="-", lw=LW):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="black",
                           linewidth=lw, linestyle=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            linespacing=1.7, fontweight="bold" if bold else "normal")


def note(ax, x, y, w, h, text, fs=5.8):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="black",
                           linewidth=0.7, linestyle=DASH))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            linespacing=1.7)


def arr(ax, p1, p2, label=None, fs=5.8, ls="-", lx=None, ly=None, ha="center", va="center"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=7,
                                 linewidth=LW, color="black", linestyle=ls,
                                 shrinkA=0, shrinkB=0))
    if label:
        ax.text(lx if lx is not None else (p1[0] + p2[0]) / 2,
                ly if ly is not None else (p1[1] + p2[1]) / 2,
                label, ha=ha, va=va, fontsize=fs, linespacing=1.6,
                bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))


def cylinder(ax, x, y, w, h, text, fs=5.8):
    ry = h * 0.13
    cx = x + w / 2
    ax.add_patch(Ellipse((cx, y + h - ry), w, 2 * ry, fill=False,
                         edgecolor="black", linewidth=LW))
    ax.plot([x, x], [y + ry, y + h - ry], color="black", lw=LW)
    ax.plot([x + w, x + w], [y + ry, y + h - ry], color="black", lw=LW)
    t = np.linspace(np.pi, 2 * np.pi, 80)
    ax.plot(cx + w / 2 * np.cos(t), y + ry + ry * np.sin(t), color="black", lw=LW)
    ax.text(cx, y + h * 0.42, text, ha="center", va="center", fontsize=fs,
            linespacing=1.7)


fig, ax = canvas(11.6, 6.5)

# ---------- 左组：单节点内部 ----------
ax.add_patch(Rectangle((0.035, 0.300), 0.470, 0.640, fill=False, edgecolor="black",
                       linewidth=0.9, linestyle=DASH))
ax.text(0.270, 0.955, "单个 RaftNode（5 个线程，各持一份）", ha="center", va="center",
        fontsize=6.6, fontweight="bold")

box(ax, 0.060, 0.838, 0.420, 0.072,
    "收件箱 inbox：RequestVote / AppendEntries / InstallSnapshot\n以及各自的 Reply（共 6 类）")
box(ax, 0.060, 0.735, 0.420, 0.070,
    "step() 主循环：TICK = 10 ms\n取消息 → 推进计时 → 检查退位 → 休眠到下一拍")
box(ax, 0.060, 0.628, 0.420, 0.075,
    "角色状态机  follower / candidate / leader\n选举 _start_election、复制 _send_append、读 _check_reads")
box(ax, 0.060, 0.512, 0.245, 0.075,
    "日志 log：逻辑下标 = base_index + 偏移\nlog[0] 为快照哨兵，不参与复制")
cylinder(ax, 0.335, 0.480, 0.150, 0.128,
         "nodeN.wal\n一行一条 JSON\n追加写 + fsync\n含 snapshot 字段", fs=5.2)
box(ax, 0.060, 0.390, 0.420, 0.070, "状态机 kv{}：_apply() 逐条应用已提交条目")

arr(ax, (0.270, 0.836), (0.270, 0.807), "_drain_inbox()", lx=0.283, ha="left")
arr(ax, (0.270, 0.733), (0.270, 0.705), "按角色分派", lx=0.283, ha="left")
arr(ax, (0.270, 0.626), (0.270, 0.589), "append 新条目 + _persist()", lx=0.256, ha="right")
arr(ax, (0.270, 0.510), (0.270, 0.462), "_apply()", lx=0.283, ha="left")
arr(ax, (0.307, 0.548), (0.333, 0.548), None)

note(ax, 0.060, 0.335, 0.420, 0.040,
     "_persist() 只追加一行，不重写整个文件；重启时 _load 取最后一行 + 找最近快照，_replay 重放", fs=5.4)

# ---------- 右组：集群与网络 ----------
ax.add_patch(Rectangle((0.545, 0.300), 0.415, 0.640, fill=False, edgecolor="black",
                       linewidth=0.9, linestyle=DASH))
ax.text(0.752, 0.955, "集群与网络（cluster.py + transport.py）", ha="center", va="center",
        fontsize=6.6, fontweight="bold")

box(ax, 0.570, 0.838, 0.365, 0.072, "客户端 Client\nrun.py / bench.py / 实验脚本")
box(ax, 0.570, 0.735, 0.365, 0.070,
    "cluster.leader()：按 id 顺序找 role == leader，跳过已 kill 的\nNotLeader / Timeout 就换下一个节点重试")

names = ["N0", "N1", "N2", "N3", "N4"]
nx0, nw, ngap = 0.566, 0.062, 0.0155
for i, n in enumerate(names):
    box(ax, nx0 + i * (nw + ngap), 0.622, nw, 0.058, n, fs=7.0, bold=True)
box(ax, 0.570, 0.500, 0.365, 0.070,
    "Network 内存总线\nnet.send()：按 set_drop / set_delay / block 投递")
note(ax, 0.570, 0.335, 0.365, 0.135,
     "5 个 RaftNode 共处一个进程，消息只经 Network 投递，\n"
     "所以丢包、延迟、分区都能在代码里注入；\n"
     "kill(i) = net.set_down(i) + node.stop()，\n"
     "重启后靠 WAL 重放恢复（图 4-1 的注入点）。", fs=5.4)

arr(ax, (0.752, 0.836), (0.752, 0.807), "put(k, v) / get(k)", lx=0.765, ha="left")
arr(ax, (0.752, 0.733), (0.752, 0.682), "把请求交给 Leader", lx=0.765, ha="left")
for i in range(5):
    x = nx0 + i * (nw + ngap) + nw / 2
    arr(ax, (x, 0.620), (x, 0.572), None, ls="--")

ax.text(0.752, 0.286, "每个节点内部即左图结构；节点之间只交换上述 6 类消息",
        ha="center", va="center", fontsize=5.8)

# ---------- 底部：持久化位置（三处）与单点说明 ----------
note(ax, 0.035, 0.130, 0.470, 0.120,
     "持久化位置（三处）：\n"
     "① 日志 = nodeN.wal，一行一条 JSON，追加写 + fsync\n"
     "② 快照 = 同一行 JSON 的 snapshot 字段，不单独成文件\n"
     "③ 数据文件 = 无：kv{} 全在内存，重启时 _load 取末行 + _replay 重建\n"
     "→ 崩溃恢复只依赖 WAL 一个文件（图 3-3）", fs=5.4)
note(ax, 0.545, 0.130, 0.415, 0.120,
     "复制组与单点：\n"
     "复制组 = N0–N4，任意 1 台崩溃不影响服务；\n"
     "单点 = Network 总线与所在进程本身，进程退出则 5 个节点同时失效\n"
     "（对应 2.6 已知失效边界）", fs=5.4)
ax.set_ylim(0.105, 1.02)

fig.savefig(OUT1, dpi=320, bbox_inches="tight", facecolor="white")
fig.savefig(OUT2, dpi=320, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("saved", OUT1)
print("saved", OUT2)