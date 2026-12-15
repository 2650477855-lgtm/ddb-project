# -*- coding: utf-8 -*-
"""按实际代码（src/raft.py、src/cluster.py、src/transport.py）绘制流程图，纯黑白无填充。
输出：D:\\分布式数据\\ddb-project\\report_figs\\flow\\
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, Polygon

OUT = r"D:\分布式数据\ddb-project\report_figs\flow"
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False
LW = 1.0
FS = 6.8
DASH = (0, (4, 3))


def canvas(w, h, top=1.06):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, top)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fs=FS, lw=LW, bold=False):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="black", linewidth=lw))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            linespacing=1.55, fontweight="bold" if bold else "normal")


def note(ax, x, y, w, h, text, fs=6.2):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor="black",
                           linewidth=0.7, linestyle=DASH))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, linespacing=1.6)


def dia(ax, cx, cy, w, h, text, fs=6.0):
    ax.add_patch(Polygon([[cx, cy + h / 2], [cx + w / 2, cy], [cx, cy - h / 2], [cx - w / 2, cy]],
                         closed=True, fill=False, edgecolor="black", linewidth=LW))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, linespacing=1.5)


def arr(ax, p1, p2, label=None, fs=6.0, ls="-", lx=None, ly=None, ha="center"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=8,
                                 linewidth=LW, color="black", linestyle=ls,
                                 shrinkA=0, shrinkB=0))
    if label:
        ax.text(lx if lx is not None else (p1[0] + p2[0]) / 2,
                ly if ly is not None else (p1[1] + p2[1]) / 2,
                label, ha=ha, va="center", fontsize=fs, linespacing=1.5,
                bbox=dict(boxstyle="square,pad=0.14", fc="white", ec="none"))


def head(ax, text, y=1.005):
    ax.text(0.030, y, text, fontsize=7.4, fontweight="bold", ha="left")


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ==================== f1 系统架构 ====================
fig, ax = canvas(11, 6.4)
box(ax, 0.335, 0.925, 0.33, 0.070, "客户端 Client（run.py / bench.py / 实验脚本）", fs=7.2, bold=True)
arr(ax, (0.50, 0.923), (0.50, 0.762))
box(ax, 0.055, 0.615, 0.89, 0.145,
    "Cluster：5 个 RaftNode 线程 + Network 内存消息总线\n"
    "net.send() 按配置决定 丢失 / 延迟 / 阻断；kill() 走 net.set_down() + node.stop()", fs=7.0, bold=True)

xs = [0.030, 0.222, 0.414, 0.606, 0.798]
roles = ["N0（leader）", "N1（follower）", "N2（follower）", "N3（follower）", "N4（follower）"]
for x, r in zip(xs, roles):
    box(ax, x, 0.150, 0.172, 0.245, "")
    ax.text(x + 0.086, 0.368, r, ha="center", va="center", fontsize=6.6, fontweight="bold")
    ax.plot([x + 0.012, x + 0.160], [0.345, 0.345], color="black", lw=0.6)
    ax.text(x + 0.086, 0.318, "RaftNode  raft.py", ha="center", va="center", fontsize=6.0)
    ax.plot([x + 0.012, x + 0.160], [0.296, 0.296], color="black", lw=0.6)
    ax.text(x + 0.086, 0.268, "状态机 kv{}", ha="center", va="center", fontsize=6.0)
    ax.plot([x + 0.012, x + 0.160], [0.240, 0.240], color="black", lw=0.6)
    ax.text(x + 0.086, 0.198, "data/node%d/node%d.wal" % (int(r[1]), int(r[1])),
            ha="center", va="center", fontsize=5.2)
    arr(ax, (x + 0.086, 0.613), (x + 0.086, 0.397), ls="--")

note(ax, 0.030, 0.015, 0.455, 0.115,
     "Client 不直连节点：cluster.leader() 扫描 role==leader 的节点，\n"
     "调用其 put / read（src/cluster.py: Client._call）；收到 NotLeader 或\n"
     "TimeoutError 就换节点重试，直到 timeout。", fs=6.0)
note(ax, 0.505, 0.015, 0.465, 0.115,
     "持久化：每个节点只有一个追加文件 nodeN.wal，_persist() 写一行 JSON\n"
     "（term / voted_for / base_index / log / commit_index / snapshot）；\n"
     "快照不是独立文件，只有刚压缩过才把 snapshot 字段一并写进这条记录。", fs=6.0)
save(fig, "f1_架构.png")

# ==================== f2 写入路径 ====================
fig, ax = canvas(13.0, 9.6)
head(ax, "① 写入路径：Client → propose → _flush_batch → AppendEntries → _advance_commit → _apply")
LX, LW_, RX, RW = 0.040, 0.330, 0.620, 0.345
LC, RC = LX + LW_ / 2, RX + RW / 2

box(ax, LX, 0.905, LW_, 0.075, "Client.put(k, v)\ncluster.leader() 找出 leader → node.put()")
box(ax, LX, 0.807, LW_, 0.075, "propose(cmd)：_assert_leader()\n不是 leader → 抛 NotLeader")
dia(ax, LC, 0.745, 0.135, 0.058, "是 leader？")
box(ax, LX, 0.618, LW_, 0.075, "入队 pending_cmds，batch_deadline = now+2ms\n（ENABLE_BATCH=False 则立即发车）")
dia(ax, LC, 0.545, 0.200, 0.062, "满 64 条 / 到 2 ms？")
box(ax, LX, 0.418, LW_, 0.075, "_flush_batch()：整批 append 到 log\ninflight[index] = fut")
box(ax, LX, 0.320, LW_, 0.075, "_persist()：整批只写一行 JSON\nflush() + os.fsync() 各一次")
box(ax, LX, 0.222, LW_, 0.075, "_broadcast_append() → _send_append(peer)\nprev_index / prev_term / entries / leader_commit")
dia(ax, LC, 0.170, 0.190, 0.055, "next ≤ base_index？")

box(ax, RX, 0.800, RW, 0.075, "_apply()：last_applied++ 应用 KV，fut.done = True\npropose 返回 index → Client 收到 ACK", fs=6.4, bold=True)
box(ax, RX, 0.700, RW, 0.075, "_advance_commit()：只认当前任期条目\nmatched ≥ majority → commit_index = n，_persist()")
box(ax, RX, 0.600, RW, 0.075, "Leader._handle_append_reply()\nmatch_index / next_index 更新，last_ack = now")
box(ax, RX, 0.500, RW, 0.075, "_reply_append(True, match_index=prev+len(entries))")
box(ax, RX, 0.400, RW, 0.075, "_persist()；leader_commit 更大则推进 commit\n_apply() 应用状态机")
box(ax, RX, 0.300, RW, 0.075, "追加 entries；下标冲突则截断\nself.log = self.log[:idx - base_index]")
dia(ax, RC, 0.240, 0.170, 0.058, "prev_term 一致？")
box(ax, RX, 0.130, RW, 0.075, "Follower._handle_append(msg)\nterm 小 → 回 success=False；term 大 → _become_follower")
box(ax, RX, 0.030, RW, 0.075, "AppendEntries 到达 follower（同进程，走 net 队列）")

arr(ax, (LC, 0.903), (LC, 0.884))
arr(ax, (LC, 0.805), (LC, 0.776))
arr(ax, (LC, 0.716), (LC, 0.695), "是", lx=LC + 0.022)
arr(ax, (LC, 0.616), (LC, 0.578))
arr(ax, (LC, 0.514), (LC, 0.495), "是", lx=LC + 0.022)
arr(ax, (LC, 0.416), (LC, 0.397))
arr(ax, (LC, 0.318), (LC, 0.299))
arr(ax, (LC, 0.220), (LC, 0.200))

note(ax, 0.395, 0.700, 0.205, 0.062, "否 → 抛 NotLeader\nClient 换节点重试", fs=5.8)
arr(ax, (LX + LW_, 0.745), (0.393, 0.745), "否", ls="--", lx=LX + LW_ + 0.018)
note(ax, 0.395, 0.505, 0.205, 0.064, "否 → 客户端线程\ncond.wait(0.001)\n谁先发现超时谁发车", fs=5.6)
arr(ax, (LX + LW_, 0.545), (0.393, 0.545), "否", ls="--", lx=LX + LW_ + 0.018)
note(ax, 0.395, 0.118, 0.205, 0.070, "是 → _send_snapshot()\n发 InstallSnapshot\n整份 kv（见 f4）", fs=5.6)
arr(ax, (LX + LW_, 0.170), (0.393, 0.170), "是", ls="--", lx=LX + LW_ + 0.018)

arr(ax, (LC, 0.143), (LC, 0.018), "否", lx=LC + 0.020, ly=0.100)
# B 方案：右列整列自下而上，到达在最下面、ACK 在最上面，箭头一律朝上
ax.plot([LC, RC], [0.018, 0.018], color="black", lw=LW)
arr(ax, (RC, 0.018), (RC, 0.028))
for y_from, y_to in [(0.105, 0.130), (0.205, 0.211), (0.269, 0.300), (0.375, 0.400),
                     (0.475, 0.500), (0.575, 0.600), (0.675, 0.700), (0.775, 0.800)]:
    arr(ax, (RC, y_from), (RC, y_to))
ax.text(RC + 0.014, 0.280, "是", fontsize=6.0, ha="left", va="center")
note(ax, 0.395, 0.210, 0.205, 0.062, "否 → 回 prev-1 作 hint\n重发（见 f6）", fs=5.8)
arr(ax, (0.600, 0.240), (0.706, 0.240), "否", ls="--", lx=0.640)
save(fig, "f2_写入路径.png")

# ==================== f3 选举（时序） ====================
fig, ax = canvas(11.8, 7.2)
head(ax, "② 选举时序（_start_election → RequestVote → _become_leader），以及 Check Quorum 退位")
LANES = [(0.180, "超时的节点 N2\n（candidate）"),
         (0.520, "投票者之一（如 N0）\n日志不旧 → 授予"),
         (0.830, "投票者之一（如 N4）\n日志落后 → 拒绝")]
TOP, BOT = 0.885, 0.300
for x, lab in LANES:
    box(ax, x - 0.115, TOP, 0.230, 0.068, lab, fs=6.4)
    ax.plot([x, x], [BOT, TOP], color="black", lw=0.8, linestyle=DASH)


def selfcall(ax, x, y, text):
    ax.add_patch(FancyArrowPatch((x, y), (x, y - 0.026), arrowstyle="-|>", mutation_scale=8,
                                 linewidth=1.1, color="black",
                                 connectionstyle="arc3,rad=-1.4", shrinkA=0, shrinkB=0))
    ax.text(x + 0.018, y - 0.010, text, ha="left", va="center", fontsize=6.0, linespacing=1.55)


def msg(ax, x1, x2, y, text, fs=6.0, ls="-"):
    arr(ax, (x1, y), (x2, y), None, ls=ls)
    ax.text((x1 + x2) / 2, y + 0.012, text, ha="center", va="bottom", fontsize=fs, linespacing=1.5)


selfcall(ax, 0.180, 0.866,
         "选举超时（0.25–0.50 s 随机）→ _start_election()\nterm+1、candidate、voted_for=self、votes={self}、_persist()")
msg(ax, 0.180, 0.830, 0.775, "RequestVote(term, last_log_index, last_log_term)　广播给全部 peer")
selfcall(ax, 0.520, 0.722,
         "_log_up_to_date 成立且本任期未投票\n→ voted_for=candidate、_persist()、_reset_timer()")
ax.text(0.830, 0.690, "_log_up_to_date 不成立\n（或本任期已投票）→ 不授予", fontsize=5.8,
        ha="center", va="center", linespacing=1.6)
msg(ax, 0.520, 0.180, 0.628, "RequestVoteReply(vote_granted=True)")
msg(ax, 0.830, 0.180, 0.580, "RequestVoteReply(vote_granted=False)")
selfcall(ax, 0.180, 0.552,
         "投票数 ≥ 3 → _become_leader()\nnext_index=last+1、match_index=0\nappend 空条目(term=当前) + _persist()")
msg(ax, 0.180, 0.830, 0.462, "AppendEntries{prev_index, prev_term, entries=[]}　（空条目即心跳）")
msg(ax, 0.520, 0.180, 0.418, "AppendEntriesReply(success=True, match_index)")
selfcall(ax, 0.180, 0.390,
         "_advance_commit()：空条目属于当前任期，多数派 match\n→ 间接提交此前任期的尾巴，此后才对外服务（E1 0.368 s）")
note(ax, 0.190, 0.150, 0.660, 0.100,
     "Check Quorum（每 50 ms 心跳时顺带检查）：now - last_ack > 0.5 s → _become_follower(term)，\n"
     "清空 pending_reads / pending_cmds / inflight；客户端收到 NotLeader 后换节点重试。", fs=6.0)

# 时刻标注 t0–t8（模板要求时序图标出时刻）
for _y, _lab in [(0.866, "t0"), (0.775, "t1"), (0.722, "t2"), (0.628, "t3"), (0.580, "t4"),
                 (0.552, "t5"), (0.462, "t6"), (0.418, "t7"), (0.390, "t8")]:
    ax.text(0.052, _y, _lab, ha="right", va="center", fontsize=5.8)
    ax.plot([0.062, 0.150], [_y, _y], color="black", lw=0.5, linestyle=(0, (1, 2)))
save(fig, "f3_选举.png")

# ==================== f4 日志下标与快照 ====================
fig, ax = canvas(11.4, 6.0)
head(ax, "③ 日志下标、快照切割与 InstallSnapshot 触发（base_index + 位置 = 逻辑下标）")
box(ax, 0.030, 0.880, 0.94, 0.095,
    "log 是列表，log[0] 永远是“快照哨兵”，只提供 term 供 prevTerm 校验，不参与复制\n"
    "last_index() = base_index + len(log) - 1        _log_at(i) = log[i - base_index]", fs=6.6)
for i in range(6):
    box(ax, 0.055 + i * 0.080, 0.775, 0.072, 0.070, str(i + 1), fs=6.2)
box(ax, 0.535, 0.775, 0.072, 0.070, "…", fs=7.0)
box(ax, 0.615, 0.775, 0.072, 0.070, "702", fs=6.2)
ax.text(0.710, 0.810, "压缩前：base_index = 0，log 长度 703\n逻辑下标 i 与列表位置相差 base_index",
        fontsize=6.4, va="center", linespacing=1.6)

arr(ax, (0.105, 0.773), (0.105, 0.710), None)
ax.text(0.125, 0.740, "_maybe_snapshot()：last_applied - base_index ≥ 100 时压到 last_applied，"
        "snapshot = {index, term, kv}，log = [哨兵] + 剩余条目",
        fontsize=6.0, ha="left", va="center")

box(ax, 0.030, 0.590, 0.150, 0.115, "快照对象\nindex = 700，term = 7\nkv{}", fs=6.0)
box(ax, 0.200, 0.590, 0.120, 0.115, "log[0]\n哨兵\nterm = 7", fs=6.0)
box(ax, 0.340, 0.590, 0.072, 0.115, "701", fs=6.2)
ax.text(0.432, 0.648, "压缩后：base_index = 700，log 长度 2\n逻辑下标 701 = 700 + 1，_log_at(701) = log[1]",
        fontsize=6.4, va="center", linespacing=1.6)

note(ax, 0.030, 0.420, 0.440, 0.135,
     "只能压到 last_applied，不能压到 commit_index：\n"
     "commit 之后还没进状态机的日志一旦压掉，就再也补不回来。", fs=6.2)
box(ax, 0.520, 0.455, 0.450, 0.100,
    "_send_append(peer)：若 next_index[peer] ≤ base_index\n→ 不再补日志，改调 _send_snapshot(peer)", fs=6.2)
note(ax, 0.520, 0.300, 0.450, 0.135,
     "Follower._handle_install_snapshot()：base_index = last_index，log 重置为 [哨兵]，\n"
     "kv 整份替换，commit_index 与 last_applied 前移，回 InstallSnapshotReply 后\n"
     "Leader 更新该 peer 的 match / next_index。", fs=6.0)
note(ax, 0.030, 0.135, 0.940, 0.130,
     "快照并不单独存成文件：_persist() 把 snapshot 字段和 term / voted_for / base_index / log / commit_index\n"
     "一起写成 nodeN.wal 里的一行 JSON；_load() 取最后一行，并扫全文件找最近一次非空的 snapshot，\n"
     "然后 _replay() 从 base_index+1 重放到 commit_index，把状态机补回来。", fs=6.2)
save(fig, "f4_日志与快照.png")

# ==================== f5 ReadIndex 读 ====================
fig, ax = canvas(10.8, 6.8)
head(ax, "④ ReadIndex 线性一致读：read → 心跳确认领导权 → 等状态机追上 → 返回")
LX, LW_ = 0.055, 0.420
RX, RW = 0.575, 0.400
LC, RC = LX + LW_ / 2, RX + RW / 2
box(ax, LX, 0.870, LW_, 0.070, "Client.get(k) → node.read(k)")
box(ax, LX, 0.775, LW_, 0.070, "_assert_leader()，否则抛 NotLeader")
box(ax, LX, 0.665, LW_, 0.085, "构造 req：index = commit_index（即 readIndex）\nacked = {self}，放入 pending_reads")
box(ax, LX, 0.555, LW_, 0.085, "_broadcast_append()\n发一轮空心跳，向多数派确认自己仍是 Leader")
dia(ax, LC, 0.480, 0.440, 0.140, "acked ≥ majority\n且 last_applied ≥ readIndex？", fs=5.8)
box(ax, LX, 0.300, LW_, 0.085, "_check_reads()：value = kv.get(key)\nreq.done = True")
box(ax, LX, 0.190, LW_, 0.075, "read() 返回 value（不早于 readIndex 的状态）", bold=True)

box(ax, RX, 0.775, RW, 0.070, "Follower._handle_append()\n空 entries 也回 AppendEntriesReply")
box(ax, RX, 0.665, RW, 0.085, "Leader._handle_append_reply()\nsuccess → 把该 peer 加进 req['acked']")
note(ax, RX, 0.230, RW, 0.390,
     "为什么要两个条件：\n\n"
     "① 多数派回话 → 说明自己没被分区，\n"
     "   读不会落到已经过期的 Leader 上；\n\n"
     "② last_applied ≥ readIndex → 说明本地\n"
     "   状态机已追到提交点，不会读到\n"
     "   “已提交还没应用”的旧值。\n\n"
     "等待期间 term 变化或退位 →\n"
     "抛 NotLeader(\"leadership lost during\n"
     "ReadIndex\")，绝不返回可疑的旧值。", fs=5.8)

arr(ax, (LC, 0.868), (LC, 0.847))
arr(ax, (LC, 0.773), (LC, 0.752))
arr(ax, (LC, 0.663), (LC, 0.642))
arr(ax, (LC, 0.553), (LC, 0.552))
arr(ax, (LC, 0.408), (LC, 0.387), "是", lx=LC + 0.022)
arr(ax, (LC, 0.298), (LC, 0.267))
arr(ax, (RX + 0.070, 0.773), (RX + 0.070, 0.752))
note(ax, 0.058, 0.055, 0.560, 0.082,
     "条件没满足 → 本轮不返回，read() 继续等；\nstep() 每轮末尾调一次 _check_reads() 复查。", fs=5.8)
ax.plot([LC - 0.220, 0.030, 0.030], [0.480, 0.480, 0.096], color="black", lw=0.8, linestyle=DASH)
arr(ax, (0.030, 0.096), (0.055, 0.096), None, ls="--")
ax.text(0.048, 0.500, "否", fontsize=5.8, ha="left", va="bottom")
save(fig, "f5_ReadIndex读.png")

# ==================== f6 冲突回退 ====================
fig, ax = canvas(10.4, 5.6)
head(ax, "⑤ 日志冲突回退：prev_term 不一致 → 回退 hint → 立即重发")
LX, LW_ = 0.040, 0.430
LC = LX + LW_ / 2
box(ax, LX, 0.810, LW_, 0.075, "Leader 发 AppendEntries(prev_index, prev_term, entries)")
box(ax, LX, 0.700, LW_, 0.085, "Follower 校验失败：term 落后 / prev > last_index /\n_log_at(prev).term ≠ prev_term")
box(ax, LX, 0.590, LW_, 0.075, "回 AppendEntriesReply(False, match_index = prev-1)")
box(ax, LX, 0.470, LW_, 0.090, "_handle_append_reply()：hint = match_index + 1\nnext_index[peer] = max(1, min(next-1, hint))")
box(ax, LX, 0.360, LW_, 0.080, "立即 _send_append(peer) 重发，不必等下一次心跳")
box(ax, LX, 0.240, LW_, 0.080, "prev_term 对上 → 追加 entries → success = True", bold=True)
note(ax, LX, 0.090, LW_, 0.115,
     "回退轮数从“冲突距离”降为 1：hint 直接给出对方最后一个\n"
     "确定匹配的下标，所以注释里写成“一次回退定位冲突点”。", fs=6.0)

box(ax, 0.545, 0.600, 0.415, 0.285,
    "为什么需要 hint\n\n"
    "只用 next-1 逐条退，冲突点在几十条之外时要退\n"
    "几十轮，每轮一次跨线程往返；带上 follower 自己的\n"
    "match_index（= prev-1）作上界，一轮就退到冲突点之前。", fs=6.0)
note(ax, 0.545, 0.090, 0.415, 0.470,
     "冲突即截断\n\n"
     "if _log_at(idx).term != entry.term:\n"
     "    self.log = self.log[:idx - base_index]\n"
     "    self.log.append(entry)\n\n"
     "截断只发生在 base_index 之后；\n"
     "已压缩进快照的部分不可回退，\n"
     "所以压缩会把“补日志”变成\n"
     "“装快照”（InstallSnapshot）。", fs=6.0)
arr(ax, (LC, 0.808), (LC, 0.787))
arr(ax, (LC, 0.698), (LC, 0.667))
arr(ax, (LC, 0.588), (LC, 0.562))
arr(ax, (LC, 0.468), (LC, 0.442))
arr(ax, (LC, 0.358), (LC, 0.322))
arr(ax, (LX + LW_, 0.515), (0.543, 0.515), "一轮退到 hint", ls="--", fs=5.8, lx=0.492, ly=0.534)
save(fig, "f6_冲突回退.png")

# ==================== f7 实验拓扑 ====================
fig, ax = canvas(11.0, 5.1)
head(ax, "⑥ 破坏实验拓扑与注入点（E1 杀进程 / E2 三二分区 / E3 杀掉再复活）")
BUS = 0.760
ax.plot([0.045, 0.545], [BUS, BUS], color="black", lw=1.2)
ax.plot([0.575, 0.945], [BUS, BUS], color="black", lw=1.2)
ax.plot([0.560, 0.560], [0.330, 0.878], color="black", lw=1.4, linestyle=(0, (7, 4)))
ax.text(0.548, 0.836, "网络分区", fontsize=6.0, ha="right", va="center")
ax.text(0.945, 0.782, "Network 内存总线：net.send / set_drop / set_delay / block",
        fontsize=6.2, ha="right")

nodes = [("N0", 0.115), ("N1", 0.295), ("N2", 0.455), ("N3", 0.660), ("N4", 0.845)]
for name, x in nodes:
    box(ax, x - 0.065, 0.470, 0.130, 0.095, name, fs=8.2, bold=True)
    ax.plot([x, x], [0.567, BUS], color="black", lw=0.9, linestyle=DASH)
ax.plot([0.062, 0.100], [0.492, 0.545], color="black", lw=1.5)
ax.plot([0.062, 0.100], [0.545, 0.492], color="black", lw=1.5)
ax.text(0.240, 0.400, "多数派 3 台：仍能选出 leader、可写", fontsize=6.4, ha="center")
ax.text(0.760, 0.400, "少数派 2 台：写请求回 NotLeader", fontsize=6.4, ha="center")

note(ax, 0.035, 0.090, 0.450, 0.275,
     "注入接口（src/transport.py、cluster.py）：\n"
     "E1 / E3：cluster.kill(i) = net.set_down(i) + node.stop()\n"
     "          cluster.revive(i) 重建节点，从 WAL 重放恢复\n"
     "E2：cluster.partition([[0,1,2], [3,4]]) 分组阻断\n"
     "set_drop(rate, src, dst) 按概率丢；set_delay(lo, hi) 加延迟\n"
     "block(a, b) 单对阻断；heal() 全部恢复；set_up(i) 重新上线", fs=5.2)
note(ax, 0.560, 0.175, 0.430, 0.190,
     "判定标准（事前写定，见附录 A）：\n"
     "E1 选举 < 3 s，200/200 已确认写入可读，丢失 0\n"
     "E2 少数派写被拒，恢复后 5 节点一致\n"
     "E3 内存日志 702→1，两轮复活节点数据完整", fs=6.0)
save(fig, "f7_拓扑.png")

print("全部完成 →", OUT)