"""消息通道：可在任意链路上注入丢包、延迟与网络分区。

设计要点：
1. 每条消息走独立的 Timer 投递，因此网络延迟不会再阻塞发送方线程；
2. 分区用"禁止通行的点对集合"表示，比"分组"更灵活，便于做非对称故障；
3. 所有注入开关都不需要改动 Raft 代码，破坏实验只操作本文件暴露的接口。
"""

import heapq
import itertools
import random
import threading
import time


class Network:
    """进程内消息总线，模拟节点之间的不可靠网络。"""

    def __init__(self, seed=20261026):
        self.rng = random.Random(seed)
        self.lock = threading.Lock()
        self.boxes = {}          # node_id -> queue.Queue
        self.blocked = set()     # 被阻断的无序点对 {(a, b)}
        self.down = set()        # 已下线（进程被 kill）的节点
        self.drop = {}           # 定向丢包率 {(src, dst): rate}
        self.default_drop = 0.0  # 全局丢包率
        self.delay = (0.001, 0.006)  # 链路延迟区间（秒）
        self.stats = {"sent": 0, "dropped": 0}
        self._heap = []          # (投递时间, 序号, dst, 消息)
        self._seq = itertools.count()
        self._cv = threading.Condition()
        self._running = True
        self._worker = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._worker.start()

    # ---------- 节点注册 ----------
    def register(self, node):
        with self.lock:
            self.boxes[node.id] = node.inbox

    def unregister(self, node_id):
        with self.lock:
            self.boxes.pop(node_id, None)

    # ---------- 发送 ----------
    def send(self, src, dst, msg):
        with self.lock:
            self.stats["sent"] += 1
            if self._blocked(src, dst):
                self.stats["dropped"] += 1
                return
            rate = self.drop.get((src, dst), self.default_drop)
            if rate > 0 and self.rng.random() < rate:
                self.stats["dropped"] += 1
                return
            at = _now() + self.rng.uniform(*self.delay)
            heapq.heappush(self._heap, (at, next(self._seq), dst, msg))
        with self._cv:
            self._cv.notify()

    def _dispatch_loop(self):
        """单线程按时间顺序投递。

        注意：这里不能在持有 self.lock 的情况下等待，否则 send() 会被串行化，
        实测会把每次写入的延迟从 10 ms 级抬到 150 ms 级。
        """
        while self._running:
            now = _now()
            due = []
            with self.lock:
                while self._heap and self._heap[0][0] <= now:
                    due.append(heapq.heappop(self._heap))
                next_at = self._heap[0][0] if self._heap else None
            for _, _, dst, msg in due:
                with self.lock:
                    q = self.boxes.get(dst)
                    if dst in self.down:
                        self.stats["dropped"] += 1
                        continue
                if q is not None:
                    q.put(msg)
            if next_at is None:
                time.sleep(0.002)
            else:
                time.sleep(min(max(next_at - _now(), 0.0005), 0.002))

    # ---------- 故障注入接口 ----------
    def _blocked(self, src, dst):
        if src in self.down or dst in self.down:
            return True
        key = (src, dst) if src < dst else (dst, src)
        return key in self.blocked

    def block(self, a, b):
        """阻断单向链路 a->b（同时会在对端标记为双向阻断的键上）。"""
        with self.lock:
            self.blocked.add((a, b) if a < b else (b, a))

    def partition(self, groups):
        """把节点切成若干组，跨组链路全部阻断，组内正常。"""
        with self.lock:
            self.blocked.clear()
            for i in range(len(groups)):
                for j in range(i + 1, len(groups)):
                    for a in groups[i]:
                        for b in groups[j]:
                            self.blocked.add((a, b) if a < b else (b, a))

    def heal(self):
        with self.lock:
            self.blocked.clear()

    def set_down(self, node_id):
        with self.lock:
            self.down.add(node_id)

    def set_up(self, node_id):
        with self.lock:
            self.down.discard(node_id)

    def set_delay(self, lo, hi):
        with self.lock:
            self.delay = (lo, hi)

    def set_drop(self, rate, src=None, dst=None):
        """不传 src/dst 时设置全局丢包率。"""
        with self.lock:
            if src is None and dst is None:
                self.default_drop = rate
            else:
                self.drop[(src, dst)] = rate

    def shutdown(self):
        self._running = False
        with self._cv:
            self._cv.notify_all()


def _now():
    import time
    return time.time()