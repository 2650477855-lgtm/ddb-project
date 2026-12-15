"""Raft 复制键值存储原型。

Windows 上默认的定时器精度是 15.6 ms，time.sleep(0.002) 实际会睡 15 ms 左右，
会把消息投递延迟放大一个数量级。这里在包初始化时把精度提到 1 ms。
"""

import ctypes
import os

if os.name == "nt":
    try:
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:
        pass