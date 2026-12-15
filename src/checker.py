"""单寄存器（single register）线性一致性检查器。

实现的是 Wing & Gong 的搜索算法：对历史做一次"能否排成一个全序"的回溯搜索，
每条读操作在它被线性化的那一刻必须返回当时寄存器的值。
复杂度最坏 O(n!)，用两个剪枝压到可接受：
    1. 只有 start <= min(end of pending) 的操作才能作为下一个，实时序约束；
    2. 读操作返回值与当前状态不符直接剪掉；已失败的状态集合做记忆化。
"""


def check_linearizable(history, key=None, initial=None):
    """返回 (是否可线性化, 线性化顺序/None, 访问过的状态数)。"""
    ops = [o for o in history if key is None or o.get("key") == key]
    if not ops:
        return True, [], 0
    ops = sorted(ops, key=lambda o: (o["start"], o["end"]))
    memo = set()
    counter = {"n": 0}

    def search(done, state, order):
        counter["n"] += 1
        if len(done) == len(ops):
            return order
        sig = (tuple(sorted(done)), state)
        if sig in memo:
            return None
        pending = [i for i in range(len(ops)) if i not in done]
        min_end = min(ops[i]["end"] for i in pending)
        for i in pending:
            op = ops[i]
            if op["start"] > min_end:
                continue          # 这条操作之前还有没线性化的操作，不能先执行它
            if op["op"] == "get":
                if op["ret"] != state:
                    continue      # 返回值与当前状态不符，剪枝
                new_state = state
            elif op["op"] == "delete":
                new_state = None
            else:
                new_state = op["value"]
            done.add(i)
            order.append(i)
            found = search(done, new_state, order)
            if found is not None:
                return found
            order.pop()
            done.remove(i)
        memo.add(sig)
        return None

    order = search(set(), initial, [])
    if order is None:
        return False, None, counter["n"]
    return True, [ops[i] for i in order], counter["n"]


def find_violation(history, key=None, initial=None):
    """给出一个具体的反例：被违反的读操作及其前后上下文，便于报告里贴证据。"""
    ok, order, _ = check_linearizable(history, key, initial)
    if ok:
        return None
    state = initial
    for op in history:
        if key is not None and op.get("key") != key:
            continue
        if op["op"] == "get" and op["ret"] != state:
            return {"read": op, "expected": state}
        if op["op"] == "put":
            state = op["value"]
        elif op["op"] == "delete":
            state = None
    return {"read": None, "expected": state}