"""并发压测脚本：给报告表 4-4 提供数字。

用法：
    python bench.py                # 默认 5 节点、8 并发、每线程 100 次写
    python bench.py -n 5 -c 8 -k 100
    python bench.py --no-batch     # 关闭批量提交，用作对照

输出：吞吐（ops/s）、延迟 p50 / p95 / p99、总耗时。
"""

import argparse
import os
import statistics
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cluster import Client, Cluster


def worker(cluster, count, lat, errors, barrier):
    client = Client(cluster, timeout=10)
    barrier.wait()
    for i in range(count):
        t = time.perf_counter()
        try:
            client.put("bench", "v%d" % i)
        except Exception as e:            # noqa: BLE001
            errors.append(type(e).__name__)
            continue
        lat.append((time.perf_counter() - t) * 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=5, help="节点数")
    ap.add_argument("-c", type=int, default=8, help="并发客户端数")
    ap.add_argument("-k", type=int, default=100, help="每个客户端的写次数")
    ap.add_argument("--no-batch", action="store_true", help="关闭批量提交")
    args = ap.parse_args()

    if args.no_batch:
        import src.raft as raft
        raft.ENABLE_BATCH = False

    cluster = Cluster(args.n, data_dir="data/bench", reset=True)
    try:
        leader = cluster.wait_leader(10)
        if leader is None:
            print("！未选出 Leader")
            return 1

        lat, errors = [], []
        barrier = threading.Barrier(args.c + 1)
        threads = [threading.Thread(target=worker,
                                    args=(cluster, args.k, lat, errors, barrier))
                   for _ in range(args.c)]
        for t in threads:
            t.start()

        barrier.wait()
        t0 = time.perf_counter()
        for t in threads:
            t.join()
        elapsed = time.perf_counter() - t0

        total = args.c * args.k
        lat.sort()

        def pct(p):
            return lat[min(len(lat) - 1, int(len(lat) * p))]

        print("模式         : %s" % ("批量提交关闭" if args.no_batch else "批量提交开启"))
        print("节点数       : %d" % args.n)
        print("并发客户端   : %d，每客户端 %d 次" % (args.c, args.k))
        print("总操作数     : %d，失败 %d" % (total, len(errors)))
        print("总耗时       : %.3f s" % elapsed)
        print("吞吐         : %.1f ops/s" % (len(lat) / elapsed))
        print("延迟 p50/p95/p99 : %.1f / %.1f / %.1f ms"
              % (pct(0.50), pct(0.95), pct(0.99)))
        return 0
    finally:
        cluster.stop()


if __name__ == "__main__":
    sys.exit(main())