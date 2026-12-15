"""功能用例与故障用例（只用标准库 unittest，避免评审者装依赖）。

运行：python -m unittest discover -s tests -v
"""

import os
import shutil
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.checker import check_linearizable
from src.cluster import Client, Cluster
from src.raft import NotLeader


class ClusterCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ddb-")
        self.cluster = Cluster(5, data_dir=os.path.join(self.tmp, "data"), seed=20261026)

    def tearDown(self):
        self.cluster.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestBasic(ClusterCase):
    def test_single_leader(self):
        leader = self.cluster.wait_leader(5)
        self.assertIsNotNone(leader)
        leaders = [n for n in self.cluster.live() if n.role == "leader"]
        self.assertEqual(len(leaders), 1)

    def test_kv_basic(self):
        client = Client(self.cluster)
        client.put("a", "1")
        self.assertEqual(client.get("a"), "1")
        client.put("a", "2")
        self.assertEqual(client.get("a"), "2")
        client.delete("a")
        self.assertIsNone(client.get("a"))

    def test_concurrent_history_is_linearizable(self):
        self.cluster.wait_leader(5)
        history = []
        lock = threading.Lock()

        def worker(wid):
            client = Client(self.cluster, timeout=8)
            for i in range(15):
                if wid == 0:
                    client.put("hot", "w%d-%d" % (wid, i))
                else:
                    client.get("hot")
            with lock:
                history.extend(client.history)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        ok, _, _ = check_linearizable(history, key="hot")
        self.assertTrue(ok, "并发历史被判为不可线性化")


class TestFault(ClusterCase):
    def test_leader_crash_no_data_loss(self):
        client = Client(self.cluster)
        old = self.cluster.wait_leader(5)
        for i in range(30):
            client.put("k%d" % i, "v%d" % i)
        self.cluster.kill(old.id)
        deadline = time.time() + 5
        new = None
        while time.time() < deadline:
            node = self.cluster.leader()
            if node is not None and node.id != old.id:
                new = node
                break
            time.sleep(0.01)
        self.assertIsNotNone(new, "崩溃后未选出新 Leader")
        for i in range(30):
            self.assertEqual(client.get("k%d" % i), "v%d" % i)

    def test_partition_minority_rejects(self):
        client = Client(self.cluster)
        client.put("p", "before")
        self.cluster.partition([{0, 1, 2}, {3, 4}])
        time.sleep(1.2)
        client.put("p", "majority")
        minor = self.cluster.nodes[3]
        with self.assertRaises((NotLeader, TimeoutError)):
            minor.put("p", "minority", timeout=1.5)
        self.cluster.heal()
        time.sleep(1.5)
        values = {self.cluster.nodes[i].kv.get("p") for i in self.cluster.ids}
        self.assertEqual(values, {"majority"})

    def test_restart_recovers_log(self):
        client = Client(self.cluster)
        leader = self.cluster.wait_leader(5)
        for i in range(20):
            client.put("r%d" % i, str(i))
        victim = [n for n in self.cluster.live() if n.id != leader.id][0]
        target = victim.commit_index
        self.cluster.kill(victim.id)
        node = self.cluster.revive(victim.id)
        deadline = time.time() + 5
        while time.time() < deadline and node.commit_index < target:
            time.sleep(0.02)
        self.assertGreaterEqual(node.commit_index, target)
        self.assertEqual(node.kv.get("r0"), "0")


class TestChecker(unittest.TestCase):
    def test_detects_violation(self):
        # 写 v1 在 t=1~2 完成，读却在 t=3~4 读到 None：违反线性一致
        history = [
            {"op": "put", "key": "x", "value": "v1", "ret": None, "start": 1.0, "end": 2.0},
            {"op": "get", "key": "x", "value": None, "ret": None, "start": 3.0, "end": 4.0},
        ]
        ok, _, _ = check_linearizable(history, key="x")
        self.assertFalse(ok)

    def test_accepts_valid_history(self):
        history = [
            {"op": "put", "key": "x", "value": "v1", "ret": None, "start": 1.0, "end": 2.0},
            {"op": "get", "key": "x", "value": None, "ret": "v1", "start": 3.0, "end": 4.0},
        ]
        ok, order, _ = check_linearizable(history, key="x")
        self.assertTrue(ok)
        self.assertEqual(len(order), 2)


if __name__ == "__main__":
    unittest.main()