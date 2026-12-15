"""集群装配与客户端：把 N 个 Raft 节点、消息总线、客户端重试串起来。"""

import os
import shutil
import time

from .raft import RaftNode, NotLeader
from .transport import Network


class Cluster:
    def __init__(self, n=5, data_dir="data", seed=20261026, reset=True, delay=(0.001, 0.006)):
        if reset:
            shutil.rmtree(data_dir, ignore_errors=True)
        self.n = n
        self.ids = list(range(n))
        self.data_dir = data_dir
        self.seed = seed
        self.net = Network(seed)
        self.net.set_delay(*delay)
        self.nodes = {}
        self.dead = set()
        for i in self.ids:
            self._spawn(i)
        for node in self.nodes.values():
            node.start()

    def _spawn(self, nid):
        node = RaftNode(nid, self.ids, self.net, self.data_dir, seed=self.seed)
        self.net.register(node)
        self.net.set_up(nid)
        self.nodes[nid] = node
        self.dead.discard(nid)
        return node

    # ---------- 故障注入 ----------
    def kill(self, nid):
        """模拟进程被 kill -9：立刻停止线程，并让网络不再向它投递消息。"""
        self.net.set_down(nid)
        node = self.nodes.get(nid)
        if node:
            node.stop()
        self.dead.add(nid)

    def revive(self, nid):
        """重启：从磁盘恢复 term / voted_for / log / commit_index。"""
        old = self.nodes.get(nid)
        if old:
            old.stop()
        node = self._spawn(nid)
        node.start()
        return node

    def partition(self, groups):
        self.net.partition(groups)

    def heal(self):
        self.net.heal()

    # ---------- 观测 ----------
    def live(self):
        return [self.nodes[i] for i in self.ids if i not in self.dead]

    def leader(self):
        for i in self.ids:
            if i in self.dead:
                continue
            if self.nodes[i].role == "leader":
                return self.nodes[i]
        return None

    def wait_leader(self, timeout=5.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            node = self.leader()
            if node is not None:
                return node
            time.sleep(0.01)
        return None

    def report(self):
        return [self.nodes[i].status() for i in self.ids]

    def stop(self):
        for node in self.nodes.values():
            node.stop()
        self.net.shutdown()


class Client:
    """客户端：只与 Leader 交互，遇到 NotLeader 自动换节点重试，并记录历史。"""

    def __init__(self, cluster, timeout=5.0):
        self.cluster = cluster
        self.timeout = timeout
        self.history = []          # 供线性一致性检查器使用

    def _call(self, fn, **kw):
        deadline = time.time() + self.timeout
        last = None
        while time.time() < deadline:
            node = self.cluster.leader()
            if node is None:
                time.sleep(0.02)
                continue
            try:
                return fn(node, **kw)
            except NotLeader as e:
                last = e
                time.sleep(0.02)
            except TimeoutError as e:
                last = e
                time.sleep(0.02)
        raise TimeoutError("no leader available: %s" % last)

    def put(self, key, value):
        start = time.time()
        idx = self._call(lambda node: node.put(key, value, self.timeout))
        end = time.time()
        self.history.append({"op": "put", "key": key, "value": value,
                             "ret": None, "start": start, "end": end})
        return idx

    def delete(self, key):
        start = time.time()
        idx = self._call(lambda node: node.delete(key, self.timeout))
        end = time.time()
        self.history.append({"op": "delete", "key": key, "value": None,
                             "ret": None, "start": start, "end": end})
        return idx

    def get(self, key):
        start = time.time()
        value = self._call(lambda node: node.read(key, self.timeout))
        end = time.time()
        self.history.append({"op": "get", "key": key, "value": None,
                             "ret": value, "start": start, "end": end})
        return value