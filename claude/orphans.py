"""取り残されたプロセスの知らせ（止めない・知らせるだけ）。

親がもう居ない・1GB 以上を確保・前に見た時（10 分以上前）から CPU がほぼ動いていない、の 3 つがそろった物を 1 回だけ知らせる。
2026-12-25 に、止まったままの Python 2 本が 16.4GB を抱えていた（docs/troubleshooting.md #40）。

  python claude/orphans.py            今の候補を全部出す（10 分の条件は見ない）
  python claude/orphans.py selftest
post_tool.py が道具のあとに notice() を呼ぶ。全部の会話を通して 10 分に 1 回だけ調べる。
"""
import json
import os
import re
import sys
import time
from pathlib import Path

STATE = Path.home() / ".claude" / "state" / "orphans.json"
EVERY, MIN_BYTES, CPU_SLACK = 600, 1_000_000_000, 1.0
NAMES = re.compile(r"^(python|pythonw|node|ffmpeg|blender|chrome-headless-shell|qgis)", re.I)


def candidates() -> list[dict]:
    import psutil
    out = []
    for p in psutil.process_iter(["pid", "name"]):
        if not NAMES.match(p.info["name"] or ""):
            continue
        try:
            mem = p.memory_info()
            size = getattr(mem, "private", mem.rss)
            if size < MIN_BYTES:
                continue
            born = p.create_time()
            try:
                if psutil.Process(p.ppid()).create_time() <= born:
                    continue  # 親が生きている
            except psutil.NoSuchProcess:
                pass
            m = re.search(r"([\w\-.]+\.(?:py|mjs|js))", " ".join(p.cmdline()))
            t = p.cpu_times()
            out.append({"key": f"{p.pid}|{int(born)}", "pid": p.pid, "what": m.group(1) if m else p.info["name"],
                        "gb": size / 1e9, "cpu": t.user + t.system, "born": born})
        except psutil.Error:
            continue
    return out


def judge(old: dict, now: float, found: list[dict]) -> tuple[dict, list[dict]]:
    """前の記録と今の候補から、新しい記録と、知らせる物を返す。"""
    seen, tell = {}, []
    for c in found:
        prev = old.get("seen", {}).get(c["key"])
        if prev and c["cpu"] - prev["cpu"] < CPU_SLACK:
            told = prev.get("told", False)
            if not told and now - prev["at"] >= EVERY:
                tell.append(c)
                told = True
            seen[c["key"]] = {**prev, "told": told}
        else:
            seen[c["key"]] = {"at": now, "cpu": c["cpu"], "told": False}
    return {"at": now, "seen": seen}, tell


def line(c: dict) -> str:
    return f"PID {c['pid']}・{c['what']}・{c['gb']:.1f}GB・{time.strftime('%m/%d %H:%M', time.localtime(c['born']))} 開始"


def notice() -> str:
    now = time.time()
    try:
        old = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    if now - old.get("at", 0) < EVERY:
        return ""
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({**old, "at": now}), encoding="utf-8")  # 先に印を付け、ほかの会話と重ねて調べない
    new, tell = judge(old, now, candidates())
    STATE.write_text(json.dumps(new), encoding="utf-8")
    if not tell:
        return ""
    return ("🧹 止まったまま、メモリを抱えて残っているプロセスがある: " + " ／ ".join(map(line, tell))
            + "。この会話が起動した物で、もう要らなければ止める。違えば止めずに、心当たりの会話へ SendMessage で知らせる。")


def selftest() -> int:
    c = {"key": "1|1", "pid": 1, "what": "x.py", "gb": 2.0, "cpu": 5.0, "born": 0}
    s1, t1 = judge({}, 1000, [c])
    s2, t2 = judge(s1, 1000 + EVERY, [c])
    s3, t3 = judge(s2, 1000 + 2 * EVERY, [c])
    _, t4 = judge(s1, 1000 + EVERY, [{**c, "cpu": 50.0}])
    _, t5 = judge(s1, 1000 + 60, [c])
    ok = (t1, len(t2), t3, t4, t5) == ([], 1, [], [], [])  # 初めて見た時は黙る・2 度目で 1 回・その後は黙る・動いている物は黙る・早すぎれば黙る
    print("RESULT: OK" if ok else "RESULT: MISSING")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "selftest" in sys.argv:
        raise SystemExit(selftest())
    rows = candidates()
    print("\n".join(map(line, rows)) if rows else "親の居ない 1GB 以上の物は無い")
