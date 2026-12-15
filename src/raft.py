"""Raft 节点：角色状态机、选举、日志复制、提交推进、线性一致读、持久化恢复。

对应报告的 3.2.1 ~ 3.2.5 五节：
    3.2.1 角色状态机与选举超时随机化  -> _start_election / _become_leader
    3.2.2 日志复制与 nextIndex/matchIndex 回退 -> _send_append / _handle_append_reply
    3.2.3 提交索引推进与跨任期提交规则 -> _advance_commit
    3.2.4 线性一致读（ReadIndex）      -> read
    3.2.5 持久化与重启恢复             -> _persist / _load / _replay
"""

import json
import os
import queue
import random
import threading
import time

FOLLOWER = "follower"
CANDIDATE = "candidate"
LEADER = "leader"

TICK = 0.01                 # 主循环节拍，单位秒
HEARTBEAT_INTERVAL = 0.05   # 心跳间隔，必须显著小于选举超时下限
ELECTION_TIMEOUT_MIN = 0.25  # 选举超时下限
ELECTION_TIMEOUT_MAX = 0.50  # 选举超时上限，随机化后避免同时参选

# 是否对持久化文件做 fsync。默认打开：写的是"追加一条记录"的形式，
# 单次 fsync 实测 0.7 ms，代价可以接受，因此保留了掉电级语义。
FSYNC = os.environ.get("DDB_FSYNC", "1") == "1"

# 批量提交（可选扩展）：多个客户端的命令攒成一批，一次持久化、一次广播。
# 关掉它就回到"每条命令一次 fsync + 一次 AppendEntries"的朴素做法，用于对照。
ENABLE_BATCH = True
BATCH_MAX = 64        # 一批最多多少条
BATCH_DELAY = 0.002   # 最多等多久（秒），保证低并发时不会白等

# 日志压缩（可选扩展）：已应用条目超过这个数就做一次快照，把快照之前的日志丢掉。
SNAPSHOT_THRESHOLD = 100


class NotLeader(Exception):
    """当前节点不是 Leader，调用方应当换一个节点重试。"""


class RaftNode:
    def __init__(self, node_id, peers, net, data_dir, seed=20261026):
        self.id = node_id
        self.peers = [p for p in peers if p != node_id]
        self.net = net
        self.majority = len(peers) // 2 + 1
        self.rng = random.Random(seed * 1000 + node_id)
        self.data_dir = data_dir

        self.lock = threading.RLock()
        self.cond = threading.Condition(self.lock)
        self.inbox = queue.Queue()

        os.makedirs(data_dir, exist_ok=True)
        self.path = os.path.join(data_dir, "node%d.wal" % node_id)
        self._fh = None

        # ---- 需要持久化的状态 ----
        self.current_term = 0
        self.voted_for = None
        # 日志下标体系：log[0] 永远是"快照哨兵"，表示 base_index 那一格；
        # 真实条目的逻辑下标 = base_index + 它在列表中的位置。
        self.base_index = 0
        self.log = [{"term": 0, "cmd": None}]
        self.commit_index = 0
        self.snapshot = None          # {"index":, "term":, "kv": {}}，未压缩时为 None
        self._snapshot_dirty = False

        # ---- 易失状态 ----
        self.last_applied = 0
        self.kv = {}                 # 状态机：key -> value
        self.role = FOLLOWER
        self.leader_id = None
        self.next_index = {}
        self.match_index = {}
        self.votes = set()
        self.pending_reads = []
        self.pending_cmds = []       # 等待组批的客户端命令
        self.inflight = {}           # 日志下标 -> 等确认的客户端请求
        self.batch_deadline = 0.0
        self.last_contact = time.time()
        self.last_broadcast = 0.0
        self.last_ack = time.time()   # 最近一次收到多数派心跳应答的时刻（Check Quorum）
        self.election_timeout = self._rand_timeout()
        self.running = True
        self.poll_ms = 0
        self.faults = 0              # 累计异常计数，便于实验观测

        self._load()
        self._replay()
        self.thread = threading.Thread(target=self._run, daemon=True, name="raft-%d" % node_id)

    # ================= 生命周期 =================
    def start(self):
        self.thread.start()
        return self

    def stop(self):
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self._fh is not None:
            try:
                self._fh.flush()
                self._fh.close()
            except OSError:
                pass
            self._fh = None

    def _run(self):
        while self.running:
            try:
                self.step()
            except Exception:            # 单次异常不应打死节点线程
                self.faults += 1
            time.sleep(TICK)

    def step(self):
        with self.cond:
            self._drain_inbox()
            now = time.time()
            if self.role == LEADER and self.pending_cmds:
                self._maybe_flush_batch(now)
            if self.role != LEADER and now - self.last_contact >= self.election_timeout:
                self._start_election()
            elif self.role == LEADER and now - self.last_broadcast >= HEARTBEAT_INTERVAL:
                self._broadcast_append()
                self.last_broadcast = now
                self._advance_commit()
                # Check Quorum：多数派长时间不回应说明自己已被分区，
                # 主动退位而不是继续对外装作 Leader（对应 2.1.2 的 C/A 取舍）
                if now - self.last_ack > ELECTION_TIMEOUT_MAX:
                    self._become_follower(self.current_term)
            self._check_reads()

    def _drain_inbox(self):
        while True:
            try:
                msg = self.inbox.get_nowait()
            except queue.Empty:
                return
            mtype = msg.get("type")
            if mtype == "RequestVote":
                self._handle_vote_request(msg)
            elif mtype == "RequestVoteReply":
                self._handle_vote_reply(msg)
            elif mtype == "AppendEntries":
                self._handle_append(msg)
            elif mtype == "AppendEntriesReply":
                self._handle_append_reply(msg)
            elif mtype == "InstallSnapshot":
                self._handle_install_snapshot(msg)
            elif mtype == "InstallSnapshotReply":
                self._handle_snapshot_reply(msg)

    # ================= 持久化 =================
    def _persist(self):
        """追加一条完整状态记录到 WAL。

        不重写整个文件、也不做 open/replace，是因为 Windows 上每开一次文件
        约 3 ms（还有杀毒软件扫描），反复 open/replace 会把单次写入从十毫秒级
        拖到百毫秒级。这里保持句柄常开，只追加一行并 flush(+fsync)。
        """
        if self._fh is None:
            self._fh = open(self.path, "a", encoding="utf-8")
        record = {
            "term": self.current_term,
            "voted_for": self.voted_for,
            "base_index": self.base_index,
            "log": self.log,
            "commit_index": self.commit_index,
            # 只有刚做过压缩时才写快照，平时为 None，避免每条记录都重复存整个状态机
            "snapshot": self.snapshot if self._snapshot_dirty else None,
        }
        self._snapshot_dirty = False
        self._fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._fh.flush()
        if FSYNC:
            os.fsync(self._fh.fileno())

    def _load(self):
        if not os.path.exists(self.path):
            return
        last = None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        last = json.loads(line)
                    except json.JSONDecodeError:
                        continue          # 崩溃时可能写了半行，忽略残缺记录
        except OSError:
            return
        if not last:
            return
        self.current_term = last.get("term", 0)
        self.voted_for = last.get("voted_for")
        self.base_index = last.get("base_index", 0)
        log = last.get("log") or []
        if log and log[0].get("term") is not None:
            self.log = log
        # 快照可能写在更早的记录里，所以要整体扫一遍，取最近一次非空的
        snap_holder = {"snap": None}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or '"snapshot"' not in line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if rec.get("snapshot"):
                        snap_holder["snap"] = rec["snapshot"]
        except OSError:
            pass
        self.snapshot = snap_holder["snap"]
        if self.snapshot:
            self.base_index = self.snapshot["index"]
            self.kv = dict(self.snapshot["kv"])
        self.commit_index = min(last.get("commit_index", 0), self.last_index())

    def _replay(self):
        """重启后从快照之后重放日志，恢复状态机。"""
        for i in range(self.base_index + 1, self.commit_index + 1):
            self._apply_one(self._log_at(i)["cmd"])
        self.last_applied = self.commit_index

    def _apply_one(self, cmd):
        if not cmd:
            return
        if cmd["op"] == "put":
            self.kv[cmd["key"]] = cmd["value"]
        elif cmd["op"] == "delete":
            self.kv.pop(cmd["key"], None)

    # ================= 工具函数 =================
    def last_index(self):
        return self.base_index + len(self.log) - 1

    def last_term(self):
        return self.log[-1]["term"]

    def _log_at(self, index):
        """按逻辑下标取日志条目；index 必须落在 [base_index, last_index] 内。"""
        return self.log[index - self.base_index]

    def _entries_from(self, index):
        return self.log[index - self.base_index:]

    def _rand_timeout(self):
        return self.rng.uniform(ELECTION_TIMEOUT_MIN, ELECTION_TIMEOUT_MAX)

    def _reset_timer(self):
        self.last_contact = time.time()
        self.election_timeout = self._rand_timeout()

    def _log_up_to_date(self, index, term):
        if term != self.last_term():
            return term > self.last_term()
        return index >= self.last_index()

    def _send(self, dst, msg):
        self.net.send(self.id, dst, msg)

    # ================= 选举 =================
    def _become_follower(self, term):
        if term > self.current_term:
            self.current_term = term
            self.voted_for = None
            self._persist()
        self.role = FOLLOWER
        self.leader_id = None
        self.pending_reads = []
        self.pending_cmds = []      # 没来得及组批的命令直接作废，客户端会收到 NotLeader 后重试
        self.inflight.clear()
        self.batch_deadline = 0.0
        self.cond.notify_all()

    def _start_election(self):
        self.current_term += 1
        self.role = CANDIDATE
        self.voted_for = self.id
        self.votes = {self.id}
        self.leader_id = None
        self._persist()
        self._reset_timer()
        msg = {
            "type": "RequestVote",
            "term": self.current_term,
            "candidate": self.id,
            "last_log_index": self.last_index(),
            "last_log_term": self.last_term(),
        }
        for p in self.peers:
            self._send(p, msg)

    def _handle_vote_request(self, msg):
        term = msg["term"]
        if term > self.current_term:
            self._become_follower(term)
        granted = False
        if term == self.current_term and self.voted_for in (None, msg["candidate"]):
            if self._log_up_to_date(msg["last_log_index"], msg["last_log_term"]):
                granted = True
                self.voted_for = msg["candidate"]
                self._persist()
                self._reset_timer()
        self._send(msg["candidate"], {
            "type": "RequestVoteReply",
            "term": self.current_term,
            "vote_granted": granted,
            "from": self.id,
        })

    def _handle_vote_reply(self, msg):
        if msg["term"] > self.current_term:
            self._become_follower(msg["term"])
            return
        if self.role != CANDIDATE or msg["term"] != self.current_term:
            return
        if not msg["vote_granted"]:
            return
        self.votes.add(msg["from"])
        if len(self.votes) >= self.majority:
            self._become_leader()

    def _become_leader(self):
        self.role = LEADER
        self.leader_id = self.id
        self.next_index = {p: self.last_index() + 1 for p in self.peers}
        self.match_index = {p: 0 for p in self.peers}
        # 上任即追加空操作条目：让新任期尽快获得一个可提交的条目，
        # 旧任期遗留条目只能随它间接提交（对应 3.2.3 的跨任期规则）
        self.log.append({"term": self.current_term, "cmd": None})
        self._persist()
        self._broadcast_append()
        self.last_broadcast = time.time()
        self.last_ack = time.time()
        self.cond.notify_all()

    # ================= 日志复制 =================
    def _broadcast_append(self):
        for p in self.peers:
            self._send_append(p)

    def _send_append(self, peer):
        ni = self.next_index.get(peer, self.last_index() + 1)
        ni = max(1, min(ni, self.last_index() + 1))
        # 对方需要的条目已经被压缩掉了，只能直接发快照
        if ni <= self.base_index:
            self._send_snapshot(peer)
            return
        prev = ni - 1
        entries = [dict(e) for e in self._entries_from(ni)] if ni <= self.last_index() else []
        self._send(peer, {
            "type": "AppendEntries",
            "term": self.current_term,
            "leader": self.id,
            "prev_index": prev,
            "prev_term": self._log_at(prev)["term"],
            "entries": entries,
            "leader_commit": self.commit_index,
        })

    def _send_snapshot(self, peer):
        snap = self.snapshot or {"index": self.base_index, "term": self.log[0]["term"],
                                 "kv": dict(self.kv)}
        self._send(peer, {
            "type": "InstallSnapshot",
            "term": self.current_term,
            "leader": self.id,
            "last_index": snap["index"],
            "last_term": snap["term"],
            "kv": snap["kv"],
        })

    def _handle_append(self, msg):
        term = msg["term"]
        if term < self.current_term:
            self._reply_append(msg["leader"], False, self.last_index(), 0)
            return
        if term > self.current_term or self.role != FOLLOWER:
            self._become_follower(term)
        self.leader_id = msg["leader"]
        self._reset_timer()

        prev = msg["prev_index"]
        if prev < self.base_index:
            # 这一段我已经压缩掉了，让 Leader 从快照之后重新对齐
            self._reply_append(msg["leader"], False, self.base_index, msg["term"])
            return
        if prev > self.last_index():
            self._reply_append(msg["leader"], False, self.last_index(), msg["term"])
            return
        if prev >= self.base_index and self._log_at(prev)["term"] != msg["prev_term"]:
            self._reply_append(msg["leader"], False, prev - 1, msg["term"])
            return

        idx = prev + 1
        changed = False
        for entry in msg["entries"]:
            if idx <= self.last_index():
                if self._log_at(idx)["term"] != entry["term"]:
                    # 冲突即截断：丢掉 base_index 之后的这一段尾巴
                    self.log = self.log[:idx - self.base_index]
                    self.log.append(dict(entry))
                    changed = True
            else:
                self.log.append(dict(entry))
                changed = True
            idx += 1
        if changed:
            self._persist()

        if msg["leader_commit"] > self.commit_index:
            self.commit_index = min(msg["leader_commit"], self.last_index())
            self._persist()
        self._apply()
        self._reply_append(msg["leader"], True, prev + len(msg["entries"]), msg["term"])

    def _reply_append(self, leader, success, match_index, term):
        self._send(leader, {
            "type": "AppendEntriesReply",
            "term": term,
            "success": success,
            "match_index": match_index,
            "from": self.id,
        })

    def _handle_append_reply(self, msg):
        if msg["term"] > self.current_term:
            self._become_follower(msg["term"])
            return
        if self.role != LEADER or msg["term"] != self.current_term:
            return
        peer = msg["from"]
        if msg["success"]:
            self.match_index[peer] = max(self.match_index.get(peer, 0), msg["match_index"])
            self.next_index[peer] = self.match_index[peer] + 1
            self.last_ack = time.time()
            for req in self.pending_reads:
                if req["term"] == self.current_term:
                    req["acked"].add(peer)
            self._advance_commit()
        else:
            hint = msg.get("match_index", 0) + 1
            self.next_index[peer] = max(1, min(self.next_index.get(peer, 1) - 1, hint))
            self._send_append(peer)

    # ================= 提交与状态机 =================
    def _advance_commit(self):
        if self.role != LEADER:
            return
        n = self.commit_index + 1
        while n <= self.last_index():
            # 关键：只提交"当前任期"的条目，旧任期条目靠当前任期条目间接提交
            if self._log_at(n)["term"] == self.current_term:
                matched = 1
                for p in self.peers:
                    if self.match_index.get(p, 0) >= n:
                        matched += 1
                if matched >= self.majority:
                    self.commit_index = n
                    self._persist()
            n += 1
        self._apply()

    def _apply(self):
        if self.last_applied >= self.commit_index:
            return
        while self.last_applied < self.commit_index:
            self.last_applied += 1
            self._apply_one(self._log_at(self.last_applied)["cmd"])
            fut = self.inflight.pop(self.last_applied, None)
            if fut is not None:
                fut["done"] = True      # 唤醒等在 propose 里的客户端线程
        self.cond.notify_all()
        self._maybe_snapshot()

    # ================= 日志压缩与快照 =================
    def _maybe_snapshot(self):
        """已应用条目攒够一批就把前面的日志折成快照丢掉。

        注意：只能压到 last_applied，不能压到 commit_index——因为日志里
        last_applied 之后的部分还没进状态机，压缩了就再也补不回来了。
        """
        if self.last_applied - self.base_index < SNAPSHOT_THRESHOLD:
            return
        index = self.last_applied
        term = self._log_at(index)["term"]
        self.snapshot = {"index": index, "term": term, "kv": dict(self.kv)}
        self.log = [{"term": term, "cmd": None}] + [dict(e) for e in self._entries_from(index + 1)]
        self.base_index = index
        self._snapshot_dirty = True
        self._persist()

    def _handle_install_snapshot(self, msg):
        term = msg["term"]
        if term < self.current_term:
            return
        if term > self.current_term or self.role != FOLLOWER:
            self._become_follower(term)
        self.leader_id = msg["leader"]
        self._reset_timer()
        if msg["last_index"] <= self.base_index:
            return
        self.base_index = msg["last_index"]
        self.log = [{"term": msg["last_term"], "cmd": None}]
        self.kv = dict(msg["kv"])
        self.snapshot = {"index": msg["last_index"], "term": msg["last_term"], "kv": dict(msg["kv"])}
        self.commit_index = max(self.commit_index, msg["last_index"])
        self.last_applied = max(self.last_applied, msg["last_index"])
        self._snapshot_dirty = True
        self._persist()
        self._send(msg["leader"], {
            "type": "InstallSnapshotReply",
            "term": self.current_term,
            "match_index": msg["last_index"],
            "from": self.id,
        })

    def _handle_snapshot_reply(self, msg):
        if msg["term"] > self.current_term:
            self._become_follower(msg["term"])
            return
        if self.role != LEADER or msg["term"] != self.current_term:
            return
        peer = msg["from"]
        self.match_index[peer] = max(self.match_index.get(peer, 0), msg["match_index"])
        self.next_index[peer] = self.match_index[peer] + 1

    # ================= 批量提交（可选扩展） =================
    def _maybe_flush_batch(self, now):
        """三种情况立刻发车：批满、超时、或者关掉了批量。

        BATCH_DELAY 是"最多等多久"。没有它，低并发时一条命令也要干等到下一个
        节拍才发出去，延迟凭空多 10 ms；有了它，单条命令最多等 2 ms 就被强制发走。
        """
        if (not ENABLE_BATCH
                or len(self.pending_cmds) >= BATCH_MAX
                or now >= self.batch_deadline):
            self._flush_batch()

    def _flush_batch(self):
        batch, self.pending_cmds = self.pending_cmds, []
        if not batch:
            return
        term = self.current_term
        index = self.last_index()
        for fut in batch:
            index += 1
            self.log.append({"term": term, "cmd": fut["cmd"]})
            fut["index"] = index
            self.inflight[index] = fut
        self._persist()             # 整批只落一次盘、只 fsync 一次
        self._broadcast_append()    # 整批只发一次 AppendEntries
        self.batch_deadline = 0.0

    # ================= 客户端接口 =================
    def _assert_leader(self, term=None):
        if self.role != LEADER:
            raise NotLeader("node %d is %s" % (self.id, self.role))
        if term is not None and self.current_term != term:
            raise NotLeader("stale term")

    def propose(self, cmd, timeout=5.0):
        """把命令交给组批器，等它被提交后再向客户端确认。

        注意这里不再是"自己 append 再等"，而是"登记一个 future 再等"：
        真正的 append 发生在 _flush_batch 里，由 Leader 线程统一做。
        """
        with self.cond:
            self._assert_leader()
            term = self.current_term
            fut = {"cmd": cmd, "index": None, "done": False}
            self.pending_cmds.append(fut)
            if not ENABLE_BATCH:
                self._flush_batch()
            else:
                if self.batch_deadline == 0.0:
                    self.batch_deadline = time.time() + BATCH_DELAY
                if len(self.pending_cmds) >= BATCH_MAX:
                    self._flush_batch()
            deadline = time.time() + timeout
            while time.time() < deadline:
                if fut["done"]:
                    return fut["index"]
                if self.role != LEADER or self.current_term != term:
                    raise NotLeader("leadership lost while waiting commit")
                # 谁先发现这批等够了时间，谁负责发车。
                # 不能只依赖 step() 里的 10 ms 节拍，否则每批白等一个节拍。
                if (ENABLE_BATCH and self.pending_cmds
                        and time.time() >= self.batch_deadline):
                    self._flush_batch()
                self.cond.wait(0.001)
        raise TimeoutError("commit timeout on node %d" % self.id)

    def put(self, key, value, timeout=5.0):
        return self.propose({"op": "put", "key": key, "value": value}, timeout)

    def delete(self, key, timeout=5.0):
        return self.propose({"op": "delete", "key": key}, timeout)

    def read(self, key, timeout=5.0):
        """ReadIndex 线性一致读。

        步骤：记录当前 commit_index 作为 readIndex -> 向多数派发一次心跳并等待应答
        -> 确认自己仍是当前任期 Leader -> 等状态机应用进度追上 readIndex -> 返回本地值。
        """
        with self.cond:
            self._assert_leader()
            req = {
                "index": self.commit_index,
                "term": self.current_term,
                "key": key,
                "acked": {self.id},
                "done": False,
                "value": None,
            }
            self.pending_reads.append(req)
            self._broadcast_append()
            self.last_broadcast = time.time()
            deadline = time.time() + timeout
            while time.time() < deadline:
                if self.role != LEADER or self.current_term != req["term"]:
                    raise NotLeader("leadership lost during ReadIndex")
                if req["done"]:
                    return req["value"]
                self.cond.wait(0.005)
        raise TimeoutError("read timeout on node %d" % self.id)

    def _check_reads(self):
        if self.role != LEADER:
            return
        done = []
        for req in self.pending_reads:
            if req["done"]:
                done.append(req)
                continue
            if len(req["acked"]) >= self.majority and self.last_applied >= req["index"]:
                req["value"] = self.kv.get(req["key"])
                req["done"] = True
                done.append(req)
        if done:
            self.cond.notify_all()

    # ================= 观测接口 =================
    def status(self):
        """只读快照（与日志压缩用的 self.snapshot 属性区分开，故命名为 status）。"""
        with self.lock:
            return {
                "id": self.id,
                "role": self.role,
                "term": self.current_term,
                "leader": self.leader_id,
                "commit": self.commit_index,
                "last_log": self.last_index(),
                "applied": self.last_applied,
            }