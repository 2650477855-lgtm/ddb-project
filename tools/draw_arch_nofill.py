# -*- coding: utf-8 -*-
"""图 2-1 系统总体架构：无填充（白底黑框）版本。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

fig, ax = plt.subplots(figsize=(11.0, 6.6))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def box(x, y, w, h, text, fs=10, bold=False, ha="center", va="center", lw=1.0):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="black", linewidth=lw))
    ax.text(x + w / 2 if ha == "center" else x + 0.006, y + h / 2, text,
            ha=ha, va=va, fontsize=fs, fontweight="bold" if bold else "normal",
            linespacing=1.5)


def arrow(p1, p2, both=False, dashed=False):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=11, linewidth=1.0, color="black",
                                 linestyle="--" if dashed else "-", shrinkA=0, shrinkB=0))


# 第一层：Client
box(0.20, 0.855, 0.60, 0.105,
    "Client 客户端\n（不知道谁是 Leader，逐个节点尝试，收到 NotLeader 就换下一个）", fs=9.5, bold=True)

# 第二层：消息总线
box(0.05, 0.685, 0.90, 0.105,
    "Network 内存消息总线\n（按配置决定：丢失 / 延迟 / 分区阻断 / 节点下线）", fs=10, bold=True)
arrow((0.50, 0.853), (0.50, 0.792), both=True)

# 第三层：五个节点
xs = [0.03, 0.22, 0.41, 0.60, 0.79]
roles = ["N0（Leader）", "N1（Follower）", "N2（Follower）", "N3（Follower）", "N4（Follower）"]
W, H, Y = 0.17, 0.50, 0.09
for x, role in zip(xs, roles):
    ax.add_patch(Rectangle((x, Y), W, H, fill=False, edgecolor="black", linewidth=1.2))
    ax.text(x + W / 2, Y + H - 0.045, role, ha="center", va="center",
            fontsize=9, fontweight="bold")
    box(x + 0.012, Y + 0.310, W - 0.024, 0.100, "Raft 状态\nterm / role / log", fs=8)
    box(x + 0.012, Y + 0.180, W - 0.024, 0.100, "KV 状态机", fs=8)
    box(x + 0.012, Y + 0.050, W - 0.024, 0.100, "WAL + 快照文件", fs=8)
    arrow((x + W / 2, 0.683), (x + W / 2, Y + H), dashed=True)

# 脚注
ax.text(0.02, 0.045, "每个节点独占 data/node0 … data/node4 目录；节点之间不互相调用方法，所有消息都经总线投递。",
        fontsize=8.5, color="#333333", ha="left")
ax.text(0.02, 0.012, "故障是被“配置”出来的，不是被“制造”出来的——这是全部破坏实验能够复现的前提。",
        fontsize=8.5, color="#555555", ha="left")

fig.savefig(r"D:\分布式数据\ddb-project\report_figs\fig2_1_arch_nofill.png",
            dpi=300, bbox_inches="tight", facecolor="white")
print("saved fig2_1_arch_nofill.png")