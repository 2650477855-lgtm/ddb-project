# -*- coding: utf-8 -*-
"""生成《流程图文字版》Word 文档：把 7 张图的框、圆柱、菱形、连线与标注逐条写成文字。"""
import os
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn

import os
OUT = os.environ.get("FIGTEXT_OUT") or r"D:\分布式数据\流程图文字版_杨亦婉.docx"
SONG = "宋体"


def set_font(run, name=SONG, size=10.5, bold=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    set_font(p.add_run(text), size=15, bold=True)


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    set_font(p.add_run(text), size=12, bold=True)


def h3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    set_font(p.add_run(text), size=10.5, bold=True)


def para(text, indent=0.0, size=10):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(indent)
    set_font(p.add_run(text), size=size)


doc = Document()
sec = doc.sections[0]
sec.left_margin = Cm(2.6)
sec.right_margin = Cm(2.6)
sec.top_margin = Cm(2.4)
sec.bottom_margin = Cm(2.4)
style = doc.styles["Normal"]
style.font.name = SONG
style.font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

title("分布式数据库大作业　报告插图文字版（照此在 draw.io 里打字）")
para("说明：以下七张图对应报告 2.2、2.5、3.2.2、3.2.4、3.2.7、4.3 六处插图位置。"
     "每个框里的文字按原文照打即可，箭头上的小字写在连线的中点。")

h2("统一画法约定")
para("1. 所有形状不填色（Fill 设为无），线条一律黑色：外框 1 磅，框内分隔线 0.5 磅，连线 0.75 磅。")
para("2. 字体宋体：框内文字 8 磅，判断分支与箭头标注 7 磅，图注 9 磅居中。")
para("3. 虚线分组框用 0.75 磅虚线，组名写在框线上方居中（不放进框内）。")
para("4. 菱形只用于“是／否”判断，分支线分别标“是”“否”。")
para("5. 数据库、日志文件统一用圆柱体，不用方框。")
para("6. 导出 PNG 时勾“透明背景”，或把背景设成白色；深色主题下默认导出黑底，插进 Word 会变黑块。")

h2("七张图一览（图号 ↔ 文件 ↔ 插入位置）")
para("图 2-1　系统总体架构　→　系统架构图.png　→　2.2 节标题下一行，宽 15.2 cm")
para("图 2-2　正常写入路径　→　正常写入路径.png　→　2.5 节第一段之后，宽 15.0 cm")
para("图 2-3　重新选举时序　→　Leader崩溃后的重新选举.png　→　2.5 节第二段之后，宽 15.0 cm")
para("图 3-1　日志冲突回退　→　日志冲突回退.png　→　3.2.2 节末，宽 14.0 cm")
para("图 3-2　ReadIndex 读　→　ReadIndex 线性一致读 .png　→　3.2.4 节末，宽 13.6 cm")
para("图 3-3　日志下标与快照　→　日志下标与快照 .png　→　3.2.7 节末，宽 14.6 cm")
para("图 4-1　破坏实验拓扑　→　破坏实验拓扑与注入点.png　→　4.3 节标题后、表 4-3 之前，宽 14.4 cm")

# ---------------- 图 2-1 ----------------
h2("图 2-1　系统总体架构（插在 2.2 节标题下一行，宽 15.2 cm）")
para("版式：左右两个虚线分组框并排，左框宽约 9 cm，右框宽约 6.5 cm，两框同高。")

h3("左框（组名：单个 RaftNode（5 个线程，各持一份））")
para("框 1（最上方）：收件箱 inbox：RequestVote / AppendEntries / InstallSnapshot 以及各自的 Reply（共 6 类）")
para("框 2：step() 主循环：TICK = 10 ms；取消息 → 推进计时 → 检查退位 → 休眠到下一拍")
para("框 3：角色状态机 follower / candidate / leader；选举 _start_election、复制 _send_append、读 _check_reads")
para("框 4（这一行左边放方框，右边并排放圆柱体）：日志 log：逻辑下标 = base_index + 偏移；log[0] 为快照哨兵，不参与复制")
para("圆柱体（在框 4 右侧）：nodeN.wal／一行一条 JSON／追加写 + fsync／含 snapshot 字段（四行字）")
para("框 5（最下方）：状态机 kv{}：_apply() 逐条应用已提交条目")
para("底部虚线小框（框 5 下方）：_persist() 只追加一行，不重写整个文件；重启时 _load 取最后一行 + 找最近快照，_replay 重放")
para("连线与标注：框1 → 框2 标 _drain_inbox()；框2 → 框3 标 按角色分派；框3 → 框4 标 append 新条目 + _persist()；"
     "框4 → 框5 标 _apply()；框4 → 圆柱体（实线箭头，不标字）")

h3("右框（组名：集群与网络（cluster.py + transport.py））")
para("框 A：客户端 Client；run.py / bench.py / 实验脚本")
para("框 B：cluster.leader()：按 id 顺序找 role == leader，跳过已 kill 的；NotLeader / Timeout 就换下一个节点重试")
para("一排五个小方框：N0　N1　N2　N3　N4（每个约 1.0 × 0.7 cm）。这就是节点编号 0–4，与 data/nodeN/nodeN.wal 一一对应，"
     "五台跑的是同一套代码，任何一台都可能是 leader，图里只是画成 N0 当 leader 的样子。")
para("框 C：Network 内存总线；net.send()：按 set_drop / set_delay / block 投递")
para("右框底部虚线小框：5 个 RaftNode 共处一个进程，消息只经 Network 投递，所以丢包、延迟、分区都能在代码里注入；"
     "kill(i) = net.set_down(i) + node.stop()，重启后靠 WAL 重放恢复")
para("连线与标注：A → B 标 put(k, v) / get(k)；B → 五个小框 标 把请求交给 Leader；"
     "五个小框各用一条虚线箭头向下连到框 C（不标字）")
para("右框下方脚注：每个节点内部即左图结构；节点之间只交换上述 6 类消息")
h3("图下方两条新增说明带（模板硬要求，必须画）")
para("左框底部虚线框（持久化位置，三处）：持久化位置（三处）——① 日志 = nodeN.wal，一行一条 JSON，追加写 + fsync；"
     "② 快照 = 同一行 JSON 的 snapshot 字段，不单独成文件；③ 数据文件 = 无，kv{} 全在内存，重启时 _load 取末行 + _replay 重建；"
     "→ 崩溃恢复只依赖 WAL 一个文件（指向图 3-3）。")
para("右框底部虚线框（复制组与单点）：复制组 = N0–N4，任意 1 台崩溃不影响服务；单点 = Network 总线与所在进程本身，"
     "进程退出则 5 个节点同时失效（对应 2.6 已知失效边界）。")
para("这两框与上方两个虚线分组框左右对齐，宽度各等于所在组框的宽度，高度约 1.6 cm，字号 7 磅。")

# ---------------- 图 2-2 ----------------
h2("图 2-2　正常写入路径（插在 2.5 节第一段之后，宽 15.0 cm）")
para("版式：分左右两列，两列箭头都朝下。左列末端（菱形⑨的“否”出口）向下走，沿两列之间的空白竖直向上，"
     "从右列最上方那个方框的左边进入；右列再自上而下走到 _apply 与 ACK。整张图成“回”字形，全图没有反方向的箭头。")
h3("左列（自上而下）")
para("① 方框：Client.put(k, v)；cluster.leader() 找出 leader → node.put()")
para("② 方框：propose(cmd)：_assert_leader()；不是 leader → 抛 NotLeader")
para("③ 菱形：是 leader？")
para("④ 方框：入队 pending_cmds，batch_deadline = now+2ms（ENABLE_BATCH=False 则立即发车）")
para("⑤ 菱形：满 64 条 / 到 2 ms？")
para("⑥ 方框：_flush_batch()：整批 append 到 log，inflight[index] = fut")
para("⑦ 方框：_persist()：整批只写一行 JSON，flush() + os.fsync() 各一次")
para("⑧ 方框：_broadcast_append() → _send_append(peer)；prev_index / prev_term / entries / leader_commit")
para("⑨ 菱形：next ≤ base_index？")
h3("右列（自上而下，箭头朝下）")
para("⑩ 方框（最上方）：AppendEntries 到达 follower（同进程，走 net 队列）　← 左列末端绕上来从这个框左边进入")
para("⑪ 方框：Follower._handle_append(msg)；term 小 → 回 success=False；term 大 → _become_follower")
para("⑫ 菱形：prev_term 一致？① 是 → 往下进 ⑬；② 否 → 向左虚线进注 d（回 prev-1 作 hint，重发）")
para("⑬ 方框：追加 entries；下标冲突则截断 self.log = self.log[:idx - base_index]")
para("⑭ 方框：_persist()；leader_commit 更大则推进 commit；_apply() 应用状态机")
para("⑮ 方框：_reply_append(True, match_index = prev + len(entries))　← Follower 处理到这里才回 Reply（raft.py:428）")
para("⑯ 方框：Leader._handle_append_reply()；match_index / next_index 更新，last_ack = now；随后调 _advance_commit()")
para("⑰ 方框：_advance_commit()：只认当前任期条目，matched ≥ majority → commit_index = n，_persist()；末尾 _apply()")
para("⑱ 方框（最下方，加粗）：_apply()：last_applied++ 应用 KV，fut.done = True；propose 返回 index → Client 收到 ACK")
h3("旁注（放在两列之间的空白处，虚线小框）")
para("注 a：否 → 抛 NotLeader，Client 换节点重试")
para("注 b：否 → 客户端线程 cond.wait(0.001)，谁先发现超时谁发车")
para("注 c：是 → _send_snapshot()，发 InstallSnapshot 整份 kv")
para("注 d：否 → 回 prev-1 作 hint，重发")
para("分支连接：③是→④，③否→注a；⑤是→⑥，⑤否→注b；⑨否→回折线，⑨是→注c；⑫是→⑬，⑫否→注d")
para("分支标签（三个菱形共六个出口，一个都不能空）：③ 的“是/否”、⑤ 的“是/否”、⑨ 的“是/否”、⑫ 的“是/否”都要写字；"
     "其中 ⑫ 的“否”是从菱形左侧引出的水平虚线，最容易漏标签或画成实线。")

# ---------------- 图 2-3 ----------------
h2("图 2-3　Leader 崩溃后的重新选举（插在 2.5 节第二段之后，宽 15.0 cm）")
para("版式：时序图。画三条竖向虚线生命线，线头各放一个方框写角色名。")
para("生命线 1（左）：超时的节点 N2（candidate）")
para("生命线 2（中）：投票者之一（如 N0）日志不旧 → 授予")
para("生命线 3（右）：投票者之一（如 N4）日志落后 → 拒绝")
h3("消息（自上而下）")
para("① 生命线 1 自调用（画 S 形回环箭头）：选举超时（0.25–0.50 s 随机）→ _start_election()；term+1、candidate、voted_for=self、votes={self}、_persist()")
para("② 生命线 1 → 生命线 3（长箭头，跨过中间那条线）：RequestVote(term, last_log_index, last_log_term)　广播给全部 peer")
para("③ 生命线 2 自调用：_log_up_to_date 成立且本任期未投票 → voted_for=candidate、_persist()、_reset_timer()")
para("④ 生命线 3 旁的普通文字：_log_up_to_date 不成立（或本任期已投票）→ 不授予")
para("⑤ 生命线 2 → 生命线 1：RequestVoteReply(vote_granted=True)")
para("⑥ 生命线 3 → 生命线 1：RequestVoteReply(vote_granted=False)")
para("⑦ 生命线 1 自调用：投票数 ≥ 3 → _become_leader()；next_index=last+1、match_index=0；append 空条目(term=当前) + _persist()")
para("⑧ 生命线 1 → 生命线 3：AppendEntries{prev_index, prev_term, entries=[]}　（空条目即心跳）")
para("⑨ 生命线 2 → 生命线 1：AppendEntriesReply(success=True, match_index)")
para("⑩ 生命线 1 自调用：_advance_commit()：空条目属于当前任期，多数派 match → 间接提交此前任期的尾巴，此后才对外服务（E1 0.368 s）")
para("底部虚线小框：Check Quorum（每 50 ms 心跳时顺带检查）：now - last_ack > 0.5 s → _become_follower(term)，"
     "清空 pending_reads / pending_cmds / inflight；客户端收到 NotLeader 后换节点重试。")
h3("时刻标注（模板硬要求，新增）")
para("在三条生命线左侧留出约 1.2 cm 空白，从最上面那条消息起往下依次写 t0 ~ t8，每个时刻用小号点线（虚线，0.5 磅）"
     "从标签引到对应那条消息的起止高度：")
para("t0 = 选举超时、_start_election()（对应 ①）")
para("t1 = RequestVote 发出、广播给全部 peer（对应 ②）")
para("t2 = 生命线 2 授予投票、_persist()（对应 ③）")
para("t3 = RequestVoteReply(vote_granted=True) 回到 candidate（对应 ⑤）")
para("t4 = RequestVoteReply(vote_granted=False) 回到 candidate（对应 ⑥）")
para("t5 = 投票数 ≥ 3、_become_leader()、append 空条目（对应 ⑦）")
para("t6 = AppendEntries{entries=[]} 心跳发出（对应 ⑧）")
para("t7 = AppendEntriesReply(success=True) 回来（对应 ⑨）")
para("t8 = _advance_commit() 提交空条目、正式对外服务（对应 ⑩）")

# ---------------- 图 3-1 ----------------
h2("图 3-1　日志冲突回退（插在 3.2.2 节末，宽 14.0 cm）")
para("版式：左列六个方框自上而下，右侧两个说明框（一个实线、一个虚线）。")
para("① 方框：Leader 发 AppendEntries(prev_index, prev_term, entries)")
para("② 方框：Follower 校验失败：term 落后 / prev > last_index / _log_at(prev).term ≠ prev_term")
para("③ 方框：回 AppendEntriesReply(False, match_index = prev-1)")
para("④ 方框：_handle_append_reply()：hint = match_index + 1；next_index[peer] = max(1, min(next-1, hint))")
para("⑤ 方框：立即 _send_append(peer) 重发，不必等下一次心跳")
para("⑥ 方框（加粗）：prev_term 对上 → 追加 entries → success = True")
para("左列底部虚线小框：回退轮数从“冲突距离”降为 1：hint 直接给出对方最后一个确定匹配的下标，"
     "所以注释里写成“一次回退定位冲突点”。")
para("右侧实线说明框（为什么需要 hint）：只用 next-1 逐条退，冲突点在几十条之外时要退几十轮，每轮一次跨线程往返；"
     "带上 follower 自己的 match_index（= prev-1）作上界，一轮就退到冲突点之前。")
para("右侧虚线说明框（冲突即截断）：if _log_at(idx).term != entry.term: self.log = self.log[:idx - base_index]；"
     "self.log.append(entry)。截断只发生在 base_index 之后；已压缩进快照的部分不可回退，"
     "所以压缩会把“补日志”变成“装快照”（InstallSnapshot）。")
para("连线与标注：①→②→③→④→⑤→⑥ 全部向下；④ → 右侧实线说明框，标“一轮退到 hint”")

# ---------------- 图 3-2 ----------------
h2("图 3-2　ReadIndex 线性一致读（插在 3.2.4 节末，宽 13.6 cm）")
para("版式：左列七个图元自上而下，右列两个方框 + 一个说明框。")
h3("左列")
para("① 方框：Client.get(k) → node.read(k)")
para("② 方框：_assert_leader()，否则抛 NotLeader")
para("③ 方框：构造 req：index = commit_index（即 readIndex）；acked = {self}，放入 pending_reads")
para("④ 方框：_broadcast_append()；发一轮空心跳，向多数派确认自己仍是 Leader")
para("⑤ 菱形：acked ≥ majority 且 last_applied ≥ readIndex？（菱形要画宽一点，两行字）")
para("⑥ 方框：_check_reads()：value = kv.get(key)；req.done = True")
para("⑦ 方框（加粗）：read() 返回 value（不早于 readIndex 的状态）")
h3("右列")
para("⑧ 方框：Follower._handle_append()；空 entries 也回 AppendEntriesReply")
para("⑨ 方框：Leader._handle_append_reply()；success → 把该 peer 加进 req['acked']")
para("⑩ 虚线说明框：为什么要两个条件——① 多数派回话 → 说明自己没被分区，读不会落到已经过期的 Leader 上；"
     "② last_applied ≥ readIndex → 说明本地状态机已追到提交点，不会读到“已提交还没应用”的旧值。"
     "等待期间 term 变化或退位 → 抛 NotLeader(\"leadership lost during ReadIndex\")，绝不返回可疑的旧值。")
para("连线与标注：①→②→③→④→⑤；⑤是→⑥→⑦；⑤否→左侧绕下来接到底部虚线框")
para("底部虚线框：条件没满足 → 本轮不返回，read() 继续等；step() 每轮末尾调一次 _check_reads() 复查。")

# ---------------- 图 3-3 ----------------
h2("图 3-3　日志下标与快照（插在 3.2.7 节末，宽 14.6 cm）")
para("版式：顶部一个说明长框，下面两排日志格子，左边两个说明框。")
para("顶部方框：log 是列表，log[0] 永远是“快照哨兵”，只提供 term 供 prevTerm 校验，不参与复制；"
     "last_index() = base_index + len(log) - 1；_log_at(i) = log[i - base_index]")
para("第一排（压缩前）：八个小方框依次写 1、2、3、4、5、6、…、702，右侧文字标：压缩前：base_index = 0，log 长度 703；"
     "逻辑下标 i 与列表位置相差 base_index")
para("两排之间的箭头与标注：_maybe_snapshot()：last_applied - base_index ≥ 100 时压到 last_applied，"
     "snapshot = {index, term, kv}，log = [哨兵] + 剩余条目")
para("第二排（压缩后）三个图元：① 方框“快照对象／index = 700，term = 7／kv{}”；② 方框“log[0]／哨兵／term = 7”；③ 小方框“701”；"
     "右侧文字标：压缩后：base_index = 700，log 长度 2；逻辑下标 701 = 700 + 1，_log_at(701) = log[1]")
para("左下虚线框：只能压到 last_applied，不能压到 commit_index：commit 之后还没进状态机的日志一旦压掉，就再也补不回来。")
para("右侧方框：_send_append(peer)：若 next_index[peer] ≤ base_index → 不再补日志，改调 _send_snapshot(peer)")
para("右侧虚线框：Follower._handle_install_snapshot()：base_index = last_index，log 重置为 [哨兵]，kv 整份替换，"
     "commit_index 与 last_applied 前移，回 InstallSnapshotReply 后 Leader 更新该 peer 的 match / next_index。")
para("底部虚线长框：快照并不单独存成文件——_persist() 把 snapshot 字段和 term / voted_for / base_index / log / commit_index "
     "一起写成 nodeN.wal 里的一行 JSON；_load() 取最后一行，并扫全文件找最近一次非空的 snapshot，"
     "然后 _replay() 从 base_index+1 重放到 commit_index，把状态机补回来。")

# ---------------- 图 4-1 ----------------
h2("图 4-1　破坏实验拓扑与注入点（插在 4.3 节标题后、表 4-3 之前，宽 14.4 cm）")
para("版式：一条横向总线在上，五个节点挂在下面，中间用竖虚线表示网络分区。")
para("横线（网络总线）：Network 内存总线：net.send / set_drop / set_delay / block（标在右侧总线上方）")
para("分区线：在 N2 和 N3 之间画一条竖直粗虚线，从左顶到节点下沿，旁标“网络分区”；总线在该处断开成左右两段。")
para("五个方框：N0（左下角画一个叉号）　N1　N2　N3　N4，每个用竖虚线向上连到总线。")
para("左侧文字：多数派 3 台：仍能选出 leader、可写")
para("右侧文字：少数派 2 台：写请求回 NotLeader")
para("左下虚线框（注入接口）：注入接口（src/transport.py、cluster.py）——E1 / E3：cluster.kill(i) = net.set_down(i) + node.stop()，"
     "cluster.revive(i) 重建节点、从 WAL 重放恢复；E2：cluster.partition([[0,1,2], [3,4]]) 分组阻断；"
     "set_drop(rate, src, dst) 按概率丢；set_delay(lo, hi) 加延迟；block(a, b) 单对阻断；heal() 全部恢复；set_up(i) 重新上线")
para("右下虚线框（判定标准）：判定标准（事前写定，见附录 A）——E1 选举 < 3 s，200/200 已确认写入可读，丢失 0；"
     "E2 少数派写被拒，恢复后 5 节点一致；E3 内存日志 702→1，两轮复活节点数据完整")

h2("图注写法（插在每张图下方居中，宋体五号）")
para("图 2-1　系统总体架构")
para("图 2-2　正常写入路径（propose → _flush_batch → AppendEntries → _advance_commit）")
para("图 2-3　Leader 崩溃后的重新选举（_start_election → RequestVote → _become_leader）")
para("图 3-1　日志冲突回退：prev_term 不一致 → 回退 hint → 立即重发")
para("图 3-2　ReadIndex 线性一致读")
para("图 3-3　日志下标、快照切割与 InstallSnapshot 触发")
para("图 4-1　破坏实验拓扑与注入点")

doc.save(OUT)
print("saved", OUT)