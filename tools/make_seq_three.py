# -*- coding: utf-8 -*-
"""严格按 src/raft.py、src/cluster.py 的实际调用链生成三张时序图：
   1 选举  _start_election / _handle_vote_request / _become_leader
   2 日志复制 propose / _flush_batch / _send_append / _handle_append / _advance_commit
   3 一致性读 read / _check_reads
白底黑线、无填充。
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

LW = 0.9
FS = 6.4
FSS = 5.8
OUT = r"D:\分布式数据\ddb-project\report_figs"


class Seq:
    def __init__(self, w_in, h_in, lanes, foot=0.0):
        self.fig, self.ax = plt.subplots(figsize=(w_in, h_in))
        self.ax.set_xlim(0, 1)
        self.ax.set_ylim(0, 1)
        self.ax.axis("off")
        self.cen = {}
        for name, x, wd in lanes:
            self.cen[name] = x
            self.ax.add_patch(Rectangle((x - wd / 2, 0.905), wd, 0.070,
                                        fill=False, edgecolor="black", linewidth=LW))
            self.ax.text(x, 0.940, name, ha="center", va="center", fontsize=FSS + 0.4)
            self.ax.plot([x, x], [0.895, 0.075 + foot], color="black", lw=0.7, ls=(0, (3, 3)))

    def arr(self, a, b, y, label="", fs=FS, ls="-", dy=0.010):
        x1, x2 = self.cen[a], self.cen[b]
        self.ax.add_patch(FancyArrowPatch((x1, y), (x2, y), arrowstyle="-|>",
                                          mutation_scale=7, linewidth=LW,
                                          linestyle=ls, color="black",
                                          shrinkA=0, shrinkB=0))
        if label:
            self.ax.text((x1 + x2) / 2, y + dy, label, ha="center", va="bottom",
                         fontsize=fs, linespacing=1.45,
                         bbox=dict(facecolor="white", edgecolor="none", pad=0.6))

    def note(self, a, y, text, w=0.215, h=0.052, fs=FSS):
        x = self.cen[a]
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h,
                                    fill=False, edgecolor="black", linewidth=LW))
        self.ax.text(x, y, text, ha="center", va="center", fontsize=fs, linespacing=1.4,
                     bbox=dict(facecolor="white", edgecolor="none", pad=0.2))

    def left(self, x, y, text, fs=FSS, ha="left"):
        self.ax.text(x, y, text, ha=ha, va="center", fontsize=fs, linespacing=1.5)

    def save(self, name):
        self.fig.savefig("%s\\%s" % (OUT, name), dpi=400, bbox_inches="tight", facecolor="white")
        print("saved", name)


# ============ 1. 选举 ============
s = Seq(9.6, 7.4, [("L0 旧 Leader", 0.09, 0.145), ("N1", 0.31, 0.10),
                   ("N2", 0.54, 0.10), ("N3", 0.75, 0.10), ("N4", 0.93, 0.085)])
s.left(0.012, 0.815, "t0  kill -9 L0\n     （心跳中断）")
s.note("N1", 0.795, "选举计时器到期（0.25–0.50 s 随机）\n_start_election()：term+1、role=candidate、\nvoted_for=N1、_persist()、_reset_timer()", w=0.30, h=0.085)
s.arr("N1", "N2", 0.700, "RequestVote(term, last_log_index, last_log_term)", ls="--")
s.arr("N1", "N3", 0.665, "", ls="--")
s.arr("N1", "N4", 0.630, "", ls="--")
s.note("N2", 0.545, "_handle_vote_request()\nterm 更大 → 先 _become_follower(term)\nterm 相等且未投票 且候选日志不旧\n→ granted，投票 + _persist() + 重置计时器", w=0.265, h=0.100)
s.note("N4", 0.545, "日志更旧 → granted=false\n（N3、N4 同 N2 处理）", w=0.16, h=0.072)
s.arr("N2", "N1", 0.430, "RequestVoteReply(granted)", ls="--")
s.arr("N4", "N1", 0.395, "granted=false", ls="--")
s.note("N1", 0.320, "votes = {N1, N2, N3} ≥ majority(3)\n_become_leader()：next_index=last+1、\nmatch_index=0、追加空条目、_persist()", w=0.30, h=0.080)
s.arr("N1", "N2", 0.215, "AppendEntries（空条目，把 commit_index 推过旧任期尾巴）", ls="-")
s.arr("N1", "N4", 0.155, "", ls="-")
s.left(0.012, 0.100, "判定：t0 → 新 Leader 可服务 = 重新选举耗时（E1 实测 0.368 s，判定线 3 s）。")
s.save("seq_election.png")

# ============ 2. 日志复制（写入） ============
s = Seq(10.0, 10.6, [("客户端 Client", 0.09, 0.15), ("Leader", 0.31, 0.11),
                     ("Follower 1", 0.55, 0.13), ("Follower 2", 0.75, 0.13),
                     ("Leader 的 WAL", 0.93, 0.145)])
s.arr("客户端 Client", "Leader", 0.845, "put(k, v) → Client.put → node.put → propose(cmd)")
s.note("Leader", 0.775, "_assert_leader()：非 Leader 直接抛 NotLeader\n（Client._call 换一个节点重试）", w=0.245, h=0.060)
s.note("Leader", 0.690, "pending_cmds.append(fut)\nbatch_deadline = now + 2 ms（BATCH_DELAY）\n满 64 条立即发车", w=0.245, h=0.078)
s.note("Leader", 0.600, "_flush_batch()：逐条 append 到 log，\n记 inflight[index] = fut", w=0.245, h=0.060)
s.arr("Leader", "Leader 的 WAL", 0.525, "_persist()：整批只追加一行、只 fsync 一次", dy=0.008)
s.arr("Leader", "Follower 1", 0.450, "_send_append(prev_index, prev_term, entries, leader_commit)")
s.arr("Leader", "Follower 2", 0.415, "同一批并发发给全部 Follower")
s.note("Follower 1", 0.345, "_handle_append()：term 检查 → 重置计时器 →\nprev_index 越界/prev_term 不符 → 回 false + hint\n相符 → 追加，冲突则截断尾巴", w=0.26, h=0.090)
s.arr("Follower 1", "Leader", 0.265, "AppendEntriesReply(success=false, match_index=hint)", ls="--")
s.note("Leader", 0.200, "next_index = min(next_index-1, hint+1)\n→ 回退一格重发（不整段重传）", w=0.245, h=0.060)
s.arr("Follower 1", "Leader", 0.140, "success=true, match_index=i → _advance_commit()", ls="--")
s.arr("Leader", "Leader 的 WAL", 0.100, "commit_index 前移 → _persist()", dy=0.006)
s.left(0.012, 0.052, "提交规则：只提交「当前任期」的条目；match_index ≥ i 的节点数 + 自己 ≥ 3/5 才前移 commit_index。")
s.left(0.012, 0.018, "_apply() 把条目应用到 KV 状态机，唤醒 inflight 里的客户端线程；客户端收到成功 = 多数派已落盘之后。")
s.save("seq_write.png")

# ============ 3. 一致性读 ReadIndex ============
s = Seq(9.6, 6.6, [("客户端 Client", 0.10, 0.15), ("Leader", 0.33, 0.11),
                   ("Follower 1", 0.58, 0.13), ("Follower 2", 0.80, 0.13)])
s.arr("客户端 Client", "Leader", 0.840, "get(k) → Client.get → node.read(k)")
s.note("Leader", 0.770, "_assert_leader()：非 Leader 抛 NotLeader", w=0.235, h=0.048)
s.note("Leader", 0.685, "readIndex = commit_index（此刻的提交位点）\nreq.acked = {自己}", w=0.235, h=0.060)
s.arr("Leader", "Follower 1", 0.605, "_broadcast_append()：发一次心跳（不带新条目）", ls="--")
s.arr("Leader", "Follower 2", 0.570, "", ls="--")
s.arr("Follower 1", "Leader", 0.500, "AppendEntriesReply(success) → acked += peer", ls="--")
s.arr("Follower 2", "Leader", 0.465, "", ls="--")
s.note("Leader", 0.385, "_check_reads()：ack 数 ≥ majority(3)\n且 last_applied ≥ readIndex\n→ value = kv.get(k)", w=0.235, h=0.070)
s.arr("Leader", "客户端 Client", 0.290, "返回 k 的当前值", ls="-")
s.left(0.012, 0.190, "为什么不能直接读本地：旧 Leader 可能已被分区，本地 KV 落后但自己不知道；")
s.left(0.012, 0.152, "先拿多数派心跳应答确认「我仍是当前任期的 Leader」，再把读点钉在 readIndex 上，")
s.left(0.012, 0.114, "等状态机追到该位点才返回 —— 读到的值一定不早于最近一次已确认写入。")
s.left(0.012, 0.062, "失败分支：等待期间 role/term 变化 → 抛 NotLeader，客户端换节点重试；超时 → 抛 TimeoutError。")
s.save("seq_read.png")