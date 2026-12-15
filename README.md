# ddb-project：基于 Raft 的复制键值存储

分布式数据库开发课程大作业 · 方向一（复制与共识）。
5 个节点在同一进程内以多线程模拟，消息走可注入故障的内存总线，因此**不需要 Docker、不需要外部数据库，一条命令即可跑通**。

## 快速开始

```bash
python run.py --demo        # 最小演示：选主 -> 读写 -> 杀主 -> 复读 -> 线性一致性检查
python run.py --exp E1      # 破坏实验 E1：杀死 Leader
python run.py --exp E2      # 破坏实验 E2：网络分区 3-2
python run.py --exp E3      # 扩展实验 E3：日志压缩前后对比
python run.py --all         # 依次跑 E1、E2、E3 并汇总
python -m unittest discover -s tests -v   # 功能与故障用例（8 条）
python bench.py                           # 并发压测（批量提交开启）
python bench.py --no-batch                # 并发压测（批量提交关闭，作对照）
```

依赖：Python 3.11+，只用标准库。**无第三方依赖**。

## 目录结构

```
ddb-project/
├── run.py                  # 唯一入口（--demo / --exp / --all）
├── README.md
├── AI_USAGE.md             # AI 使用明细（指导书要求）
├── requirements.txt
├── src/
│   ├── __init__.py         # Windows 定时器精度修正（15.6ms -> 1ms）
│   ├── transport.py        # 消息通道：丢包 / 延迟 / 分区 / 节点下线
│   ├── raft.py             # Raft 节点：选举、日志复制、提交、ReadIndex、WAL
│   ├── cluster.py          # 集群装配 + 客户端（自动寻主、重试、记录历史）
│   ├── checker.py          # 单寄存器线性一致性检查器（Wing & Gong）
│   └── experiments.py      # E1、E2 实验脚本与证据落盘
├── tests/                  # pytest 用例
├── evidence/               # 按实验编号存 command.txt / output.log / meta.txt
└── data/                   # 各节点 WAL（可随时删除，重启后自动重建）
```

## 关键参数

| 参数 | 取值 | 位置 |
| --- | --- | --- |
| 节点数 | 5（`--nodes` 可调） | `run.py` |
| 心跳间隔 | 50 ms | `src/raft.py: HEARTBEAT_INTERVAL` |
| 选举超时 | 250–500 ms 随机 | `src/raft.py: ELECTION_TIMEOUT_*` |
| 链路延迟 | 1–6 ms | `src/cluster.py: delay` |
| 随机种子 | 20261026 | `Cluster(seed=...)` |
| 持久化 | 每个节点一条 WAL，追加写 + fsync | `src/raft.py: _persist` |
| 快照阈值 | 已应用条目超过 100 条触发压缩 | `src/raft.py: SNAPSHOT_THRESHOLD` |
| 批量提交 | 最多攒 64 条 / 最多等 2 ms | `src/raft.py: BATCH_MAX / BATCH_DELAY` |

## 已实现 / 未实现

已实现：角色状态机与随机化选举超时、日志复制与 nextIndex/matchIndex 回退、仅当前任期条目可提交、
ReadIndex 线性一致读、Check Quorum（少数派 Leader 主动退位）、WAL 持久化与重启重放、
单寄存器线性一致性检查器、两项破坏实验与证据留痕、**批量提交**、**日志压缩与快照（含 InstallSnapshot）**。

扩展的实际效果（5 节点、固定种子、`bench.py` 实测）：

| 并发客户端 | 关闭批量 | 开启批量 | 说明 |
| --- | --- | --- | --- |
| 8 | 284.8 ops/s，p50 26.5 ms，p99 48.9 ms | 287.1 ops/s，p50 26.2 ms，p99 51.8 ms | 无收益：每批多等 2 ms，而 8 并发本身填不满流水线 |
| 32 | 469.3 ops/s，p50 63.0 ms，p99 121.5 ms | 647.2 ops/s，p50 46.5 ms，p99 89.4 ms | 1.38 倍：多条命令共用一次持久化与一次 AppendEntries |
| 64 | 485.2 ops/s，p50 124.8 ms，p99 234.0 ms | 945.9 ops/s，p50 65.6 ms，p99 102.7 ms | 1.95 倍：并发越高，合并收益越明显 |

日志压缩的实际效果（5 节点、写入 700 条、杀掉一个 follower 再复活，`run.py --exp E3` 实测）：

| 指标 | 不压缩 | 压缩（阈值 100） |
| --- | --- | --- |
| Leader 内存中日志条数 | 702 | 1 |
| Leader base_index | 0 | 700 |
| 复活节点追平耗时 | 0.891 s | 0.255 s |
| 复活节点数据完整性 | 通过 | 通过（base_index=700，走 InstallSnapshot） |

未实现（报告 5.2 节「不足」直接引用）：成员变更、多 key 事务的线性一致性检查
（检查器只覆盖单 key）。

## 复现说明

随机种子固定为 20261026，选举超时由种子派生，因此每次运行的选举耗时在同一量级但不会逐毫秒一致；
报告 4.3 节引用的数字均来自 `evidence/summary.json`。