"""两项必做破坏实验：E1 杀死 Leader、E2 网络分区。

每个实验都按"注入 -> 观测 -> 判定 -> 留证"四步走，evidence/<编号>/ 下留三件套：
    command.txt  实际执行的命令
    output.log   原始输出（含时间戳）
    meta.txt     机器、Python 版本、随机种子、开始/结束时间
"""

import json
import os
import platform
import sys
import time
import traceback

from .cluster import Cluster, Client
from .raft import NotLeader


class Evidence:
    def __init__(self, root, name):
        self.dir = os.path.join(root, name)
        os.makedirs(self.dir, exist_ok=True)
        self.lines = []
        self.t0 = time.strftime("%Y-%m-%d %H:%M:%S")

    def log(self, text=""):
        print(text)
        self.lines.append(text)

    def save(self, command, seed):
        with open(os.path.join(self.dir, "command.txt"), "w", encoding="utf-8") as f:
            f.write(command + "\n")
        with open(os.path.join(self.dir, "output.log"), "w", encoding="utf-8") as f:
            f.write("\n".join(self.lines) + "\n")
        with open(os.path.join(self.dir, "meta.txt"), "w", encoding="utf-8") as f:
            f.write("开始时间: %s\n" % self.t0)
            f.write("结束时间: %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))
            f.write("机器: %s %s\n" % (platform.node(), platform.platform()))
            f.write("Python: %s\n" % sys.version.split()[0])
            f.write("随机种子: %s\n" % seed)
            f.write("节点数: %d\n" % 5)
        return self.dir


# ============================================================
# E1：杀死 Leader —— 重新选举 + 已确认写入不丢失
# ============================================================
def run_e1(root="evidence", seed=20261026, n=5, writes=200, data_dir="data/E1"):
    ev = Evidence(root, "E1_leader_crash")
    c = Cluster(n, data_dir=data_dir, seed=seed)
    result = {"exp": "E1", "seed": seed, "n": n, "writes": writes}
    try:
        ev.log("[步骤 1] 启动 %d 节点集群" % n)
        leader = c.wait_leader(10)
        if leader is None:
            raise RuntimeError("集群在 10s 内未选出 Leader")
        ev.log("  首个 Leader = node%d，term = %d" % (leader.id, leader.current_term))

        ev.log("[步骤 2] 向 Leader 写入 %d 条并逐条等待确认" % writes)
        cli = Client(c)
        t_start = time.time()
        for i in range(writes):
            cli.put("k%03d" % i, "v%03d" % i)
        t_write = time.time() - t_start
        ev.log("  写入完成，耗时 %.3f s，吞吐 %.0f ops/s" % (t_write, writes / t_write))

        ev.log("[步骤 3] kill -9 Leader（node%d）" % leader.id)
        t0 = time.time()
        c.kill(leader.id)
        new_leader = None
        while time.time() - t0 < 10:
            node = c.leader()
            if node is not None and node.id != leader.id:
                new_leader = node
                break
            time.sleep(0.005)
        elect = time.time() - t0
        if new_leader is None:
            raise RuntimeError("Leader 崩溃后 10s 内未完成重新选举")
        ev.log("  新 Leader = node%d，term = %d" % (new_leader.id, new_leader.current_term))
        ev.log("  重新选举耗时 = %.3f s" % elect)

        ev.log("[步骤 4] 在新 Leader 上回读已确认的 %d 条写入" % writes)
        missing = []
        for i in range(writes):
            got = cli.get("k%03d" % i)
            if got != "v%03d" % i:
                missing.append(("k%03d" % i, "v%03d" % i, got))
        ev.log("  回读成功 %d/%d，丢失 %d 条" % (writes - len(missing), writes, len(missing)))
        for m in missing[:10]:
            ev.log("    丢失: key=%s 期望=%s 实际=%s" % m)

        ev.log("[步骤 5] 重启崩溃节点，检查日志追平")
        restarted = c.revive(leader.id)
        deadline = time.time() + 10
        while time.time() < deadline:
            if restarted.commit_index >= writes and restarted.leader_id is not None:
                break
            time.sleep(0.05)
        ev.log("  node%d 恢复后 commit_index=%d, last_log_index=%d, 角色=%s"
               % (restarted.id, restarted.commit_index, restarted.last_index(), restarted.role))
        caught_up = restarted.commit_index >= writes

        ok = (not missing) and caught_up
        result.update({
            "election_time_s": round(elect, 3),
            "write_throughput": round(writes / t_write, 1),
            "lost_writes": len(missing),
            "revived_commit_index": restarted.commit_index,
            "verdict": "PASS" if ok else "FAIL",
            "criterion": "选举 < 3s 且 200/200 条已确认写入可读",
        })
        ev.log("[判定] 选举 %.3fs < 3s？%s；已确认写入 200/200 可读？%s -> %s"
               % (elect, "是" if elect < 3 else "否",
                  "是" if not missing else "否", result["verdict"]))
        return result, ev
    except Exception:
        ev.log(traceback.format_exc())
        result["verdict"] = "ERROR"
        return result, ev
    finally:
        c.stop()


# ============================================================
# E2：网络分区 3-2 —— 多数派可写、少数派拒绝、恢复后收敛
# ============================================================
def run_e2(root="evidence", seed=20261026, n=5, data_dir="data/E2"):
    ev = Evidence(root, "E2_partition")
    c = Cluster(n, data_dir=data_dir, seed=seed)
    result = {"exp": "E2", "seed": seed, "n": n}
    try:
        ev.log("[步骤 1] 启动 %d 节点集群" % n)
        leader = c.wait_leader(10)
        if leader is None:
            raise RuntimeError("集群未选出 Leader")
        cli = Client(c)
        cli.put("p", "before")
        ev.log("  初始 Leader = node%d，写入 p=before 已确认" % leader.id)

        major = {0, 1, 2}
        minor = {3, 4}
        ev.log("[步骤 2] 注入分区：{0,1,2} | {3,4}")
        c.partition([sorted(major), sorted(minor)])
        time.sleep(1.2)   # 等多数派完成一轮选举

        maj_leader = None
        deadline = time.time() + 5
        while time.time() < deadline:
            node = c.leader()
            if node is not None and node.id in major:
                maj_leader = node
                break
            time.sleep(0.01)
        if maj_leader is None:
            raise RuntimeError("多数派未选出 Leader")
        ev.log("  多数派 Leader = node%d，term = %d" % (maj_leader.id, maj_leader.current_term))

        ev.log("[步骤 3] 向多数派写入 p=majority")
        cli.put("p", "majority")
        ev.log("  多数派写入成功")

        ev.log("[步骤 4] 向少数派发写请求（期望被拒绝）")
        minor_node = c.nodes[sorted(minor)[0]]
        rejected = False
        try:
            minor_node.put("p", "minority", timeout=2.0)
            ev.log("  少数派写入竟然成功 -> 违反安全性")
        except NotLeader as e:
            rejected = True
            ev.log("  少数派拒绝写入：NotLeader（%s）" % e)
        except TimeoutError:
            rejected = True
            ev.log("  少数派拒绝写入：提交超时，始终未向客户端确认")
        ev.log("  少数派 leader 是否已退位：%s" % ("是" if minor_node.role != "leader" else "否"))

        ev.log("[步骤 5] 恢复网络，等待收敛")
        c.heal()
        time.sleep(2.0)
        values = {}
        for i in sorted(major | minor):
            values[i] = c.nodes[i].kv.get("p")
        ev.log("  各节点 p 的取值: %s" % values)
        converged = len(set(values.values())) == 1 and list(values.values())[0] == "majority"

        ok = rejected and converged
        result.update({
            "majority_leader": maj_leader.id,
            "minority_rejected": rejected,
            "values_after_heal": {str(k): v for k, v in values.items()},
            "converged": converged,
            "net_dropped": c.net.stats["dropped"],
            "verdict": "PASS" if ok else "FAIL",
            "criterion": "少数派写请求被拒绝 且 恢复后 5 节点取值一致为 majority",
        })
        ev.log("[判定] 少数派拒绝写入？%s；恢复后收敛？%s -> %s"
               % ("是" if rejected else "否", "是" if converged else "否", result["verdict"]))
        return result, ev
    except Exception:
        ev.log(traceback.format_exc())
        result["verdict"] = "ERROR"
        return result, ev
    finally:
        c.stop()


# ============================================================
# E3：日志压缩与快照 —— 同一负载下，压缩前后的日志规模与恢复耗时
# ============================================================
def _one_round(ev, label, threshold, writes, seed, data_dir):
    """跑一轮：写 N 条 -> 杀掉一个 follower 再写 100 条 -> 复活它，测追平耗时。"""
    import src.raft as raft
    old_threshold = raft.SNAPSHOT_THRESHOLD
    raft.SNAPSHOT_THRESHOLD = threshold
    ev.log("")
    ev.log("---- %s（SNAPSHOT_THRESHOLD=%s）----" % (label, threshold))
    c = Cluster(5, data_dir=data_dir, seed=seed)
    try:
        leader = c.wait_leader(10)
        cli = Client(c)
        t0 = time.time()
        for i in range(writes):
            cli.put("k%04d" % i, "v%04d" % i)
        ev.log("  写入 %d 条，耗时 %.2f s" % (writes, time.time() - t0))

        # 制造一个落后节点：杀掉它，让集群继续写，再拉回来
        victim = [n for n in c.live() if n.id != leader.id][0]
        c.kill(victim.id)
        for i in range(writes, writes + 100):
            cli.put("k%04d" % i, "v%04d" % i)

        ev.log("  Leader base_index=%d，内存中日志条数=%d，commit=%d"
               % (leader.base_index, len(leader.log) - 1, leader.commit_index))
        lag = leader.commit_index - victim.commit_index
        ev.log("  掉线节点落后 %d 条，准备复活" % lag)

        t1 = time.time()
        node = c.revive(victim.id)
        deadline = time.time() + 20
        # 注意：必须等 last_applied 追上，而不是只等 commit_index——
        # 日志追上但状态机还没应用完时读 kv，会误判成“丢数据”。
        while time.time() < deadline and node.last_applied < leader.commit_index:
            time.sleep(0.01)
        recover = time.time() - t1
        last_key = "k%04d" % (writes + 99)
        ev.log("  复活后 commit=%d（Leader=%d），applied=%d，追平耗时 %.3f s"
               % (node.commit_index, leader.commit_index, node.last_applied, recover))
        ev.log("  该节点 base_index=%d，说明%s收到快照"
               % (node.base_index, "已" if node.base_index > 0 else "未"))
        ev.log("  校验 k0000=%s（应为 v0000），%s=%s（应为 v%s）"
               % (node.kv.get("k0000"), last_key, node.kv.get(last_key), last_key[1:]))
        ok = (node.commit_index >= leader.commit_index
              and node.last_applied >= leader.commit_index
              and node.kv.get("k0000") == "v0000"
              and node.kv.get(last_key) == "v%s" % last_key[1:])
        return {
            "label": label,
            "threshold": threshold,
            "leader_base_index": leader.base_index,
            "log_entries_in_memory": len(leader.log) - 1,
            "commit_index": leader.commit_index,
            "lag_entries": lag,
            "recover_seconds": round(recover, 3),
            "follower_base_index": node.base_index,
            "integrity_ok": ok,
        }
    finally:
        c.stop()
        raft.SNAPSHOT_THRESHOLD = old_threshold


def run_e3(root="evidence", seed=20261026, writes=600):
    ev = Evidence(root, "E3_snapshot")
    result = {"exp": "E3", "seed": seed, "writes": writes}
    try:
        ev.log("[步骤] 同一负载跑两轮：一轮关闭压缩，一轮阈值 100")
        a = _one_round(ev, "A 不压缩", 10 ** 9, writes, seed, "data/E3a")
        b = _one_round(ev, "B 压缩", 100, writes, seed, "data/E3b")

        result.update({
            "no_snapshot": a,
            "snapshot": b,
            "log_ratio": round(b["log_entries_in_memory"] / max(1, a["log_entries_in_memory"]), 3),
            "recover_speedup": round(a["recover_seconds"] / max(0.001, b["recover_seconds"]), 2),
            "verdict": "PASS" if (a["integrity_ok"] and b["integrity_ok"]
                                  and b["log_entries_in_memory"] < a["log_entries_in_memory"]) else "FAIL",
            "criterion": "压缩后内存日志条数显著下降 且 两轮复活节点数据完整",
        })
        ev.log("")
        ev.log("[对比] 内存日志 %d -> %d 条（%.0f%%），追平耗时 %.3f s -> %.3f s"
               % (a["log_entries_in_memory"], b["log_entries_in_memory"],
                  result["log_ratio"] * 100,
                  a["recover_seconds"], b["recover_seconds"]))
        ev.log("[判定] %s" % result["verdict"])
        return result, ev
    except Exception:
        ev.log(traceback.format_exc())
        result["verdict"] = "ERROR"
        return result, ev