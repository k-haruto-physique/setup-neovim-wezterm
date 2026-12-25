"""PC の重さを、切れ目なく記録する（瞬間の値で判断しないため）。

  python claude/pc_log.py run --hours 8      5 秒ごとに記録（1 行＝その 5 秒間の平均・抜けなし）。ふだんはログオンタスク「Claude PC Log」が
                                             動かしている（登録＝register-pc-log-task.ps1）ので、手では要らない
  python claude/pc_log.py days               日ごとのまとめ（メモリの増設を決める時など）
  python claude/pc_log.py report --min 60    直近 60 分のまとめ（平均・真ん中・上位 1 割・張り付いていた時間）

指標:
  busy = % Processor Time（コアが動いていた時間の割合）＝この PC のタスクマネージャの「CPU」と合う方（本人の見ている値がほぼ 100%）
  cpu  = % Processor Utility（クロックの上がり下がりも入れた仕事の量。遅くなっていると、全部のコアが動いていても 100% にならない）
  gpu  = GPU の種類ごと（3D・コピー・動画など）の合計のうち、いちばん高い物。複数の GPU は別々に見て、高い方
置き場＝~/.claude/state/pc-log/<日付>.jsonl（14 日で消す）。
"""
import collections
import ctypes
import json
import os
import re
import statistics as st
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

DIR = Path.home() / ".claude" / "state" / "pc-log"
STEP = 5
PATHS = {"cpu": r"\Processor Information(_Total)\% Processor Utility", "busy": r"\Processor Information(_Total)\% Processor Time",
         "clock": r"\Processor Information(_Total)\% Processor Performance", "free": r"\Memory\Available MBytes",
         "commit": r"\Memory\Committed Bytes", "limit": r"\Memory\Commit Limit", "paging": r"\Memory\Pages Input/sec",
         "idle": r"\PhysicalDisk(_Total)\% Idle Time", "gpu": r"\GPU Engine(*)\Utilization Percentage", "vram": r"\GPU Adapter Memory(*)\Dedicated Usage",
         "proc": r"\Process(*)\% Processor Time", "ws": r"\Process(*)\Working Set - Private", "pb": r"\Process(*)\Private Bytes"}


class Value(ctypes.Structure):
    _fields_ = [("status", w.DWORD), ("v", ctypes.c_double)]


class Item(ctypes.Structure):
    _fields_ = [("name", w.LPWSTR), ("value", Value)]


class Pdh:
    def __init__(self):
        self.d, self.q, self.c = ctypes.WinDLL("pdh"), ctypes.c_void_p(), {}
        self.d.PdhOpenQueryW(None, 0, ctypes.byref(self.q))
        for k, p in PATHS.items():
            h = ctypes.c_void_p()
            if self.d.PdhAddEnglishCounterW(self.q, p, 0, ctypes.byref(h)) == 0:
                self.c[k] = h
        self.d.PdhCollectQueryData(self.q)

    def collect(self):
        self.d.PdhCollectQueryData(self.q)

    def one(self, k):
        v = Value()
        ok = k in self.c and self.d.PdhGetFormattedCounterValue(self.c[k], 0x200 | 0x8000, None, ctypes.byref(v)) == 0
        return v.v if ok else None

    def many(self, k) -> list[tuple[str, float]]:
        if k not in self.c:
            return []
        size, n = w.DWORD(0), w.DWORD(0)
        self.d.PdhGetFormattedCounterArrayW(self.c[k], 0x200 | 0x8000, ctypes.byref(size), ctypes.byref(n), None)
        buf = ctypes.create_string_buffer(size.value + 4096)
        size = w.DWORD(len(buf))
        if self.d.PdhGetFormattedCounterArrayW(self.c[k], 0x200 | 0x8000, ctypes.byref(size), ctypes.byref(n), buf):
            return []
        return [(x.name, x.value.v) for x in ctypes.cast(buf, ctypes.POINTER(Item))[:n.value] if x.value.status in (0, 1)]


def sample(p: Pdh) -> dict:
    p.collect()
    r = {k: p.one(k) for k in ("cpu", "busy", "clock", "free", "commit", "limit", "paging", "idle")}
    eng = collections.Counter()
    for name, v in p.many("gpu"):
        if m := re.search(r"luid_(\w+?)_phys.*engtype_(.*)$", name):
            eng[m.group(1), m.group(2)] += v
    top = collections.Counter()
    for name, v in p.many("proc"):
        if name not in ("_Total", "Idle"):
            top[re.sub(r"#\d+$", "", name)] += v / os.cpu_count()
    mem = {}
    for k in ("ws", "pb"):
        g = collections.Counter()
        for name, v in p.many(k):
            if name not in ("_Total", "Idle"):
                g[re.sub(r"#\d+$", "", name)] += v / 2**30
        mem[k] = {n: round(v, 2) for n, v in g.most_common(12) if v >= .1}
    num = lambda v, d=1: None if v is None else round(v, d)
    return {"t": int(time.time()), "cpu": num(r["cpu"]), "busy": num(r["busy"]), "clock": num(r["clock"]), "free": num((r["free"] or 0) / 1024),
            "commit": num((r["commit"] or 0) / 2**30), "limit": num((r["limit"] or 0) / 2**30), "paging": num(r["paging"], 0),
            "disk": num(100 - (r["idle"] if r["idle"] is not None else 100)), "gpu": num(max(eng.values(), default=0)),
            "vram": num(max((v for _, v in p.many("vram")), default=0) / 2**30, 2), "top": {k: round(v, 1) for k, v in top.most_common(8) if v >= .3}, **mem}


def run(hours: float) -> int:
    DIR.mkdir(parents=True, exist_ok=True)
    lock = open(DIR / "run.lock", "a+b")
    import msvcrt
    try:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        print("もう記録している")
        return 0
    p, end, day = Pdh(), time.time() + hours * 3600, ""
    while time.time() < end:
        if day != (day := time.strftime("%Y%m%d")):  # 始めと、日が変わった時に、古い記録を消す
            for f in DIR.glob("*.jsonl"):
                if time.time() - f.stat().st_mtime > 14 * 86400:
                    f.unlink()
        time.sleep(STEP)
        with open(DIR / f"{time.strftime('%Y%m%d')}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(sample(p), ensure_ascii=False) + "\n")
    return 0


def rows(minutes: float) -> list[dict]:
    out = []
    for f in sorted(DIR.glob("*.jsonl"))[-(int(minutes // 1440) + 2):]:
        out += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.endswith("}")]
    return [r for r in out if r["t"] >= time.time() - minutes * 60]


def days() -> int:
    print("日付  記録    CPU 平均  95%以上  クロック  空き平均  1GB未満  2GB未満")
    for f in sorted(DIR.glob("*.jsonl")):
        r = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.endswith("}")]
        if r:
            n, h = len(r), STEP / 3600
            print(f"{f.stem[4:6]}/{f.stem[6:]} {n * h:5.1f}時間 {st.mean(x['busy'] or 0 for x in r):6.0f}% {sum((x['busy'] or 0) >= 95 for x in r) / n:7.0%} {st.mean(x['clock'] or 0 for x in r):8.0f}%"
                  f" {st.mean(x['free'] for x in r):7.1f}GB {sum(x['free'] < 1 for x in r) * h * 60:6.0f}分 {sum(x['free'] < 2 for x in r) * h * 60:6.0f}分")
    return 0


def report(minutes: float) -> int:
    r = rows(minutes)
    if len(r) < 3:
        print("記録がまだ無い")
        return 1
    print(f"{time.strftime('%m/%d %H:%M', time.localtime(r[0]['t']))}〜{time.strftime('%H:%M', time.localtime(r[-1]['t']))}・{len(r) * STEP / 60:.0f} 分ぶん")
    for k, name, unit in (("busy", "CPU（タスクマネージャと同じ）", "%"), ("cpu", "CPU（クロックも入れた仕事の量）", "%"), ("clock", "クロック（基準を 100）", "%"),
                          ("gpu", "GPU", "%"), ("vram", "GPU のメモリ", "GB"), ("free", "実メモリの空き", "GB"), ("commit", "確保", "GB"), ("disk", "ディスク", "%")):
        v = sorted(x[k] for x in r if x[k] is not None)
        if v:
            print(f"  {name}: 平均 {st.mean(v):.1f}{unit}・真ん中 {st.median(v):.1f}・下位1割 {v[len(v) // 10]:.1f}・上位1割 {v[-max(1, len(v) // 10)]:.1f}")
    print(f"  CPU が 95% 以上だった時間: {sum((x['busy'] or 0) >= 95 for x in r) / len(r):.0%}・実メモリの空きが 1GB 未満: {sum(x['free'] < 1 for x in r) / len(r):.0%}")
    top = collections.Counter()
    for x in r:
        top.update(x["top"])
    print("  使っていた物（平均）: " + "・".join(f"{k} {v / len(r):.1f}%" for k, v in top.most_common(8)))
    m = [x for x in r if "ws" in x]
    low = sorted(m, key=lambda x: x["free"])[:max(1, len(m) // 10)]
    for rows_, k, name in ((m, "ws", "実メモリを持っていた物（平均）"), (low, "ws", "空きがいちばん少なかった 1 割の時"), (m, "pb", "確保していた物（平均・ページファイルの分も）")):
        g = collections.Counter()
        for x in rows_:
            g.update(x[k])
        if rows_:
            print(f"  {name}: " + "・".join(f"{n} {v / len(rows_):.2f}GB" for n, v in g.most_common(9)))
    return 0


if __name__ == "__main__":
    if sys.stdout:  # 常駐の時（pythonw）は無い
        sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["days"]:
        raise SystemExit(days())
    get = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    raise SystemExit(run(get("--hours", 8)) if a[:1] == ["run"] else report(get("--min", 60)) if a[:1] == ["report"] else (print(__doc__) or 2))
