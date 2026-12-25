"""重い処理の流し役。CPU とメモリの空き待ち・メモリ不足で落ちた時の自動の流し直し。

  python C:/Users/81809/Documents/Repositories/setup-neovim-wezterm/claude/heavy.py run --name 20261225_yt --retry 2 -- python build.py …
  python …/heavy.py status

- 対象＝動画の絵作り・書き出し・3D・大きい PDF や画像の点検など、数分以上 CPU を使い切る物。短い命令には使わない。
- **本数は決めない**（本人 12/25「何本までってきめないほうがいいとおもうけど」）。その時の空きだけで決める:
  ほかに重い物が無ければすぐ流す／あれば、CPU の直近 1 分の平均が 90% を切った時に流す（瞬間の値では決めない）／5 分待っても空かなければ、メモリさえあれば流す。
  メモリの残りが --need GB（何も付けなければ 3）を切っている間だけは、始めずに待つ。
  余裕は小さめ＝本人 12/25「あまり安全いきすぎても処理おそくなるからギリギリねらってくれるといい」。はみ出して落ちた分は --retry で拾う。
- **--retry N**: メモリ不足で落ちた時だけ、空くのを待って頭から流し直す（N 回まで・20 秒、40 秒…と間を空ける）。ほかの理由の失敗は流し直さない。
  何度流しても結果が同じ物（書き出し・点検）にだけ付ける。**投稿・送信・データベースへの書き込みをする命令には付けない**（途中まで済んだ分が二重になる）。
- **--max GB**（何も付けなければ 12）: この命令と子が使えるメモリの上限。超えると、その命令だけが失敗する（PC 全体を巻き込まない）。上限まで使った物は、流し直しても同じなので流し直さない。
- この道具が終わると（落ちても）、口が空き、残った子のプロセスも終わる＝取り残しが出ない。
- 優先度は「通常」。「通常以下」にすると、CPU が 100% の間ほとんど進まない（2026-12-25 の実測: 3D の描画が 6 分で 0 コマ → 通常に戻すと 40 秒で 6 コマ）。端末の反応を残したい時だけ --low。
- 待つのは --wait 分まで（何も付けなければ 60）。始められなければ終了コード 75。ほかは、流した命令の終了コードをそのまま返す。
"""
import ctypes
import json
import msvcrt
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

FILES = 64  # 印のファイルの数（本数の上限ではなく、番号の用意）
CPU_ROOM, SETTLE = 90, 20  # ほかの物が流れている時は、使用の平均がこの % 未満で、前の 1 本を始めてからこの秒数がたってから
WINDOW, SPAN = 60, 40  # 平均を取る秒数・これだけたまるまでは判断しない
PATIENCE = 300  # CPU の空きを待つのはこの秒数まで
DIR = Path(os.environ.get("HEAVY_DIR") or Path.home() / ".claude" / "state" / "heavy")
GB = 1 << 30
MIN_PHYS = 0.5  # 実メモリの空きがこれを切っていたら始めない
PC_SHORT = 4.0  # 流している間の残りが一度もこれを切らなければ、PC 全体の不足ではない
MEM_CODES = {0xC0000017, 0xC000012D, 0xC0000142}  # メモリ不足・確保の上限・（確保できずに）起動の失敗
MEM_TEXT = re.compile(rb"MemoryError|WinError 1455|paging file is too small|Cannot allocate memory|Unable to allocate|bad_alloc|bad allocation"
                      rb"|not enough memory|Insufficient memory|out of memory|" + "ページング ファイルが小さすぎる".encode("utf-8"), re.I)


# ---- メモリ ----
class MemStatus(ctypes.Structure):
    _fields_ = [("n", w.DWORD), ("load", w.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("phys", "phys_free", "limit", "left", "v", "vf", "x")]


def memory() -> tuple[float, float]:
    """(これから確保できる量, 実メモリの空き)。単位は GB。確保できる量には、ページファイルがこれから広がる分も入れる。"""
    m = MemStatus(n=ctypes.sizeof(MemStatus))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    grow = 0
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management") as k:
            top = sum(int(x.split()[-1]) << 20 for x in winreg.QueryValueEx(k, "PagingFiles")[0] if x.strip())
        grow = max(0, min(top - (m.limit - m.phys), shutil.disk_usage("C:/").free - 5 * GB))
    except (OSError, ValueError, IndexError):
        pass
    return (m.left + grow) / GB, m.phys_free / GB


# ---- 命令と子をひとまとめにする（上限・取り残しの防止） ----
class Limits(ctypes.Structure):
    _fields_ = [("t1", ctypes.c_longlong), ("t2", ctypes.c_longlong), ("flags", w.DWORD), ("ws1", ctypes.c_size_t), ("ws2", ctypes.c_size_t),
                ("active", w.DWORD), ("affinity", ctypes.c_size_t), ("prio", w.DWORD), ("sched", w.DWORD), ("io", ctypes.c_ulonglong * 6),
                ("proc_mem", ctypes.c_size_t), ("job_mem", ctypes.c_size_t), ("peak_proc", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]


class Job:
    """自分をジョブに入れる＝これから起こす子が全部入る。自分が終わると、残った子も終わる。"""

    def __init__(self, max_gb: float):
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.cap = int(max_gb * GB)
        self.h = k.CreateJobObjectW(None, None)
        lim = Limits(flags=0x200 | 0x2000, job_mem=self.cap)
        self.ok = bool(self.h and k.SetInformationJobObject(self.h, 9, ctypes.byref(lim), ctypes.sizeof(lim))
                       and k.AssignProcessToJobObject(self.h, k.GetCurrentProcess()))
        if not self.ok:
            say("上限を付けられなかった（そのまま流す）")

    def hit_cap(self, lowest: float) -> bool:
        """落ちた原因が、この命令自身か。lowest＝流している間の、PC の残りの最小（GB）。落ちた後の残りは、その命令の分が空いて増えるので使わない。"""
        if not self.ok:
            return False
        lim = Limits()
        self.k.QueryInformationJobObject(self.h, 9, ctypes.byref(lim), ctypes.sizeof(lim), None)
        return lim.peak_job > self.cap * 0.85 or lowest > PC_SHORT  # 後ろ＝PC はずっと足りていたのに確保できなかった


# ---- 口（同時に流せる数） ----
def acquire(root: Path, slots: int = FILES):
    """空いている口を 1 つ取る。取れたら (開いたファイル, 番号)、無ければ None。"""
    root.mkdir(parents=True, exist_ok=True)
    for i in range(1, slots + 1):
        f = open(root / f"slot-{i}.lock", "a+b")
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return f, i
        except OSError:
            f.close()
    return None


def cpu_busy() -> float:
    """前に呼んだ時から今までの、CPU の使用の平均（%）。測れなければ「空き無し」とみなす。"""
    try:
        import psutil
        return psutil.cpu_percent(None)
    except ImportError:
        return 100.0


def roomy(root: Path, hist: list[tuple[float, float]]) -> bool:
    """もう 1 本流せる空きが CPU にあるか。始めたばかりの物があれば、その重さが出るまで待つ。"""
    newest = max((p.stat().st_mtime for p in root.glob("slot-*.json")), default=0)
    if time.time() - newest < SETTLE or not hist or hist[-1][0] - hist[0][0] < SPAN:
        return False
    return sum(v for _, v in hist) / len(hist) < CPU_ROOM


def holders(root: Path) -> list[str]:
    out = []
    for i in sorted(int(p.stem[5:]) for p in root.glob("slot-*.lock")):
        with open(root / f"slot-{i}.lock", "a+b") as f:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                try:
                    d = json.loads((root / f"slot-{i}.json").read_text(encoding="utf-8"))
                    out.append(f"{d['name']}（{d['what']}・{(time.time() - d['at']) / 60:.0f} 分前から）")
                except (OSError, ValueError, KeyError):
                    out.append("（名前なし）")
    return out


# ---- 流す ----
def say(text: str) -> None:
    print("[heavy] " + text, file=sys.stderr, flush=True)


def execute(cmd: list[str], low: bool, mem=memory) -> tuple[int, bytes, float]:
    """命令を流す。エラーの出力はそのまま見せながら最後の 16KB を取っておき、PC の残りの最小も 2 秒ごとに見ておく。"""
    lowest = mem()[0]
    p = subprocess.Popen(cmd, stderr=subprocess.PIPE, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if low else 0)
    tail = bytearray()

    def pump():
        while chunk := os.read(p.stderr.fileno(), 8192):
            sys.stderr.buffer.write(chunk)
            sys.stderr.buffer.flush()
            tail.extend(chunk)
            del tail[:-16384]
    t = threading.Thread(target=pump, daemon=True)
    t.start()
    while True:
        try:
            rc = p.wait(2)
            break
        except subprocess.TimeoutExpired:
            lowest = min(lowest, mem()[0])
    t.join(5)
    return rc, bytes(tail), lowest


def memory_death(rc: int, tail: bytes) -> bool:
    return rc != 0 and (rc & 0xFFFFFFFF in MEM_CODES or bool(MEM_TEXT.search(tail)))


def wait_turn(root: Path, need: float, end: float, poll: float, mem, cpu):
    told, since, hist = "", time.time(), []
    cpu()  # ここから測り始める
    while True:
        left, phys = mem()
        short = left < need or phys < MIN_PHYS
        if not short and (not holders(root) or roomy(root, hist) or time.time() - since > PATIENCE) and (got := acquire(root)):
            return got
        why = (f"メモリの空き待ち（残り {left:.1f}GB・実メモリの空き {phys:.1f}GB／要る分 {need:g}GB）" if short
               else f"CPU の空き待ち（流れている物＝{'・'.join(holders(root))}）")
        if why[:4] != told:
            say(why)
            told = why[:4]
        if time.time() > end:
            say("待つ時間を過ぎた＝流していない。" + why)
            return None
        time.sleep(poll)
        now = time.time()
        hist = [x for x in hist if x[0] > now - WINDOW] + [(now, cpu())]


def run(name: str, wait_min: float, cmd: list[str], root: Path = DIR, poll: float = 3, low: bool = False,
        need: float = 3, retry: int = 0, pause: float = 20, mem=memory, cpu=cpu_busy, hit_cap=lambda lowest: False) -> int:
    what = next((Path(c).name for c in cmd if c.endswith((".py", ".js", ".mjs", ".ps1"))), Path(cmd[0]).name)
    for n in range(retry + 1):
        got = wait_turn(root, need, time.time() + wait_min * 60, poll, mem, cpu)
        if not got:
            return 75
        f, i = got
        try:
            (root / f"slot-{i}.json").write_text(json.dumps({"name": name, "what": what, "at": time.time()}, ensure_ascii=False), encoding="utf-8")
            t0, others = time.time(), len(holders(root)) - 1
            rc, tail, lowest = execute(cmd, low, mem)
            with open(root / "history.jsonl", "a", encoding="utf-8") as h:  # 実績（何本重なったか・落ちたか）
                h.write(json.dumps({"start": int(t0), "end": int(time.time()), "name": name, "what": what, "others": others, "rc": rc,
                                    "lowest_gb": round(lowest, 1), "mem_death": memory_death(rc, tail)}, ensure_ascii=False) + "\n")
        finally:
            f.close()
        if not memory_death(rc, tail):
            break
        if hit_cap(lowest):
            say("メモリ不足で落ちた。この命令自身が上限（--max）まで使っている＝流し直しても同じなので、やめた。")
            break
        if n == retry:
            say("メモリ不足で落ちた。" + (f"{retry} 回流し直しても同じだった＝やめた。" if retry else "何度流しても結果が同じ命令なら、--retry 2 を付けて流し直す。"))
            break
        say(f"メモリ不足で落ちた。{pause * (n + 1):g} 秒おいて、空いたら流し直す（{n + 1}/{retry} 回目）。")
        time.sleep(pause * (n + 1))
    return rc if rc < 1 << 31 else rc - (1 << 32)


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    py, res = sys.executable, []

    def ok(label, cond):
        res.append(bool(cond))
        print(("OK " if cond else "NG ") + label)
    many = lambda: (30.0, 5.0)
    j = Job.__new__(Job)
    j.ok, j.cap, j.h, j.k = True, 12 * GB, None, ctypes.WinDLL("kernel32")
    ok("PC 全体の不足は、命令のせいにしない（流し直す側）", not j.hit_cap(0.8))
    ok("PC が足りていたのに落ちたら、命令のせい", j.hit_cap(20.0))
    go = lambda code, **k: run("t", k.pop("wait", 1), [py, "-c", code], root, poll=.02, pause=.02, **{"mem": many, "cpu": lambda: 100.0, **k})
    global PATIENCE, SPAN
    idle = lambda: 40.0
    keep, SPAN = (PATIENCE, SPAN), 0
    ok("ほかに無ければ、CPU が混んでいてもすぐ流し、終了コードを返す", go("raise SystemExit(7)") == 7)
    ok("終わったら印が外れ、実績が残る", holders(root) == [] and '"rc": 7' in (root / "history.jsonl").read_text(encoding="utf-8"))
    a, b = acquire(root), acquire(root)
    os.utime(root / "slot-1.json", (0, 0))
    ok("流れている物がある時は、CPU が空くまで待つ", len(holders(root)) == 2 and go("pass", wait=0.002) == 75)
    ok("CPU が空いていれば、何本目でも流す", go("raise SystemExit(5)", cpu=idle) == 5)
    ok("始めたばかりの物があれば、その重さが出るまで待つ", go("pass", wait=0.002, cpu=idle) == 75)
    for q in root.glob("slot-*.json"):
        os.utime(q, (0, 0))
    SPAN = 40
    ok("一瞬空いただけでは流さない", go("pass", wait=0.002, cpu=idle) == 75)
    PATIENCE = 0
    ok("待ちすぎたら、CPU が混んでいても流す", go("raise SystemExit(6)") == 6)
    ok("待ちすぎても、メモリが無ければ流さない", go("pass", wait=0.002, mem=lambda: (2.0, 5.0)) == 75)
    PATIENCE, SPAN = keep
    a[0].close()
    b[0].close()
    ok("メモリが足りなければ始めない", go("pass", wait=0.001, mem=lambda: (2.0, 5.0)) == 75)
    seq = iter([(2.0, 5.0), (30.0, 0.4)])
    ok("メモリが空けば始める", go("pass", mem=lambda: next(seq, (30.0, 5.0))) == 0)
    cnt = root / "n.txt"
    fail_once = f"import pathlib;p=pathlib.Path({str(cnt)!r});n=len(p.read_text()) if p.exists() else 0;p.write_text('x'*(n+1));\nif n<1: raise MemoryError"
    ok("メモリ不足なら流し直して成功する", go(fail_once, retry=2) == 0 and cnt.read_text() == "xx")
    cnt.unlink()
    ok("--retry が無ければ流し直さない", go(fail_once) == 1 and cnt.read_text() == "x")
    cnt.write_text("")
    ok("ほかの失敗は流し直さない", go(f"open({str(cnt)!r},'a').write('x');raise ValueError", retry=2) == 1 and cnt.read_text() == "x")
    cnt.write_text("")
    ok("流し直しは決めた回数まで", go(f"open({str(cnt)!r},'a').write('x');raise MemoryError", retry=2) == 1 and cnt.read_text() == "xxx")
    env = {**os.environ, "HEAVY_DIR": str(root / "s"), "PYTHONUTF8": "1"}
    r = subprocess.run([py, __file__, "run", "--need", "0", "--max", "0.4", "--retry", "2", "--", py, "-c", "bytearray(900_000_000)"],
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    ok("上限を超えた命令だけが落ち、流し直さない", r.returncode == 1 and "上限（--max）" in r.stderr)
    pid = root / "pid.txt"
    child = f"import subprocess,sys,pathlib;p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);pathlib.Path({str(pid)!r}).write_text(str(p.pid))"
    subprocess.run([py, __file__, "run", "--need", "0", "--", py, "-c", child], env=env, capture_output=True, timeout=60)
    time.sleep(.5)
    alive = subprocess.run(["tasklist", "/FI", f"PID eq {pid.read_text()}", "/NH"], capture_output=True, text=True, errors="replace").stdout
    ok("残った子も一緒に終わる", pid.read_text() not in alive)
    print("RESULT: OK" if all(res) else "RESULT: MISSING")
    return 0 if all(res) else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        return selftest()
    if a[:1] == ["status"]:
        DIR.mkdir(parents=True, exist_ok=True)
        h, (left, phys) = holders(DIR), memory()
        print(f"流れている物 {len(h)} 本・これから確保できるメモリ {left:.1f}GB・実メモリの空き {phys:.1f}GB" + "".join("\n  " + x for x in h))
        return 0
    if a[:1] != ["run"] or "--" not in a or a[-1] == "--":
        print(__doc__)
        return 2
    opt, cmd = a[1:a.index("--")], a[a.index("--") + 1:]
    get = lambda k, d: opt[opt.index(k) + 1] if k in opt else d
    job = Job(float(get("--max", 12)))
    return run(get("--name", "（名前なし）"), float(get("--wait", 60)), cmd, low="--low" in opt,
               need=float(get("--need", 3)), retry=int(get("--retry", 0)), hit_cap=job.hit_cap)


if __name__ == "__main__":
    raise SystemExit(main())
