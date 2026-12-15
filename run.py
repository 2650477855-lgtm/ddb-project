#!/usr/bin/env python3
"""唯一入口。

    python run.py --demo            跑一遍最小演示（选主 -> 读写 -> 杀主 -> 复读）
    python run.py --exp E1          杀死 Leader 实验，结果写入 evidence/E1_leader_crash/
    python run.py --exp E2          网络分区实验，结果写入 evidence/E2_partition/
    python run.py --exp E3          日志压缩实验，结果写入 evidence/E3_snapshot/
    python run.py --all             依次跑 E1、E2、E3，并汇总成 evidence/summary.json
"""

import argparse
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cluster import Cluster, Client
from src.checker import check_linearizable
from src import experiments


def banner(text):
    print("\n" + "=" * 68)
    print(text)
    print("=" * 68)


def show(cluster, title):
    print("\n--- %s ---" % title)
    print("%-6s %-10s %-6s %-8s %-8s %-9s" % ("节点", "角色", "term", "commit", "lastLog", "applied"))
    for snap in cluster.report():
        print("%-6s %-10s %-6d %-8d %-8d %-9d" % (
            "node%d" % snap["id"], snap["role"], snap["term"],
            snap["commit"], snap["last_log"], snap["applied"]))


def run_demo(n=5):
    banner("演示：%d 节点 Raft 复制键值存储" % n)
    cluster = Cluster(n, data_dir="data/demo")
    try:
        print("[1] 等待选举")
        leader = cluster.wait_leader(10)
        if leader is None:
            print("！10 秒内没有选出 Leader")
            return 1
        print("    Leader = node%d, term = %d" % (leader.id, leader.current_term))
        time.sleep(0.3)
        show(cluster, "选举完成后的集群状态")

        print("\n[2] 客户端读写")
        client = Client(cluster)
        client.put("user:1", "alice")
        client.put("user:2", "bob")
        print("    put user:1 = alice  -> ok")
        print("    put user:2 = bob    -> ok")
        print("    get user:1 = %s" % client.get("user:1"))
        client.delete("user:2")
        print("    delete user:2")
        print("    get user:2 = %s（应为 None）" % client.get("user:2"))

        print("\n[3] 杀掉 Leader，等待重新选举")
        old = cluster.leader()
        t0 = time.time()
        cluster.kill(old.id)
        new = None
        while time.time() - t0 < 10:
            node = cluster.leader()
            if node is not None and node.id != old.id:
                new = node
                break
            time.sleep(0.005)
        if new is None:
            print("！重新选举失败")
            return 1
        print("    node%d 被 kill，%.3f s 后 node%d 成为新 Leader（term=%d）"
              % (old.id, time.time() - t0, new.id, new.current_term))
        print("    在新 Leader 上读 user:1 = %s（崩溃前已确认的写入）" % client.get("user:1"))
        show(cluster, "故障切换后的集群状态")

        print("\n[4] 线性一致性检查（单 key 历史）")
        for key in ("user:1", "user:2"):
            ok, order, visited = check_linearizable(client.history, key=key)
            print("    key=%-8s 可线性化=%s，搜索状态数=%d" % (key, "是" if ok else "否", visited))
        print("\n演示结束。")
        return 0
    finally:
        cluster.stop()


def run_exp(name):
    func = {"E1": experiments.run_e1, "E2": experiments.run_e2, "E3": experiments.run_e3}[name]
    result, ev = func()
    ev.save(command="python run.py --exp %s" % name, seed=20261026)
    banner("%s 结果" % name)
    for k, v in result.items():
        print("  %-22s %s" % (k, v))
    print("\n证据目录：%s" % ev.dir)
    return result


def main():
    ap = argparse.ArgumentParser(description="Raft 复制键值存储原型")
    ap.add_argument("--demo", action="store_true", help="跑最小演示")
    ap.add_argument("--exp", choices=["E1", "E2", "E3"], help="跑指定破坏实验")
    ap.add_argument("--all", action="store_true", help="依次跑全部破坏实验并汇总")
    ap.add_argument("--nodes", type=int, default=5, help="节点数，默认 5")
    args = ap.parse_args()

    if args.demo:
        sys.exit(run_demo(args.nodes))
    if args.exp:
        sys.exit(0 if run_exp(args.exp).get("verdict") == "PASS" else 2)
    if args.all:
        results = [run_exp("E1"), run_exp("E2"), run_exp("E3")]
        os.makedirs("evidence", exist_ok=True)
        with open(os.path.join("evidence", "summary.json"), "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        banner("汇总")
        for r in results:
            print("  %-4s %-6s %s" % (r["exp"], r["verdict"], r.get("criterion", "")))
        print("\n汇总文件：evidence/summary.json")
        sys.exit(0 if all(r.get("verdict") == "PASS" for r in results) else 2)
    ap.print_help()


if __name__ == "__main__":
    main()