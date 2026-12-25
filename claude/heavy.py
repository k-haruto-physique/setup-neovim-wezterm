"""重い処理の順番待ち。PC 全体で同時に 2 本まで。空くまで待ってから流す。

  python C:/Users/81809/Documents/Repositories/setup-neovim-wezterm/claude/heavy.py run --name 20261225_yt -- python build.py …
  python …/heavy.py status

- 対象＝動画の絵作り・書き出し・3D・大きい PDF や画像の点検など、数分以上 CPU を使い切る物。短い命令には使わない。
- 優先度は「通常」のまま流す。「通常以下」にすると、CPU が 100% の間ほとんど進まず、枠だけを占める（2026-12-25 の実測: 3D の描画が 6 分で 0 コマ → 通常に戻すと 40 秒で 6 コマ）。端末の反応を残したい時だけ --low。
- 印は、この道具が終われば（落ちても）自動で外れる＝返し忘れが無い。
- 待つのは --wait 分まで（何も付けなければ 60）。空かなければ終了コード 75 で、何も流さない。ほかは、流した命令の終了コードをそのまま返す。
"""
import json
import msvcrt
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SLOTS = 2
DIR = Path.home() / ".claude" / "state" / "heavy"


def acquire(root: Path, slots: int = SLOTS):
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


def holders(root: Path, slots: int = SLOTS) -> list[str]:
    out = []
    for i in range(1, slots + 1):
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


def run(name: str, wait_min: float, cmd: list[str], root: Path = DIR, slots: int = SLOTS, poll: float = 5, low: bool = False) -> int:
    t0, told = time.time(), False
    while not (got := acquire(root, slots)):
        if not told:
            print(f"順番待ち: 使用中＝{'・'.join(holders(root, slots))}", file=sys.stderr, flush=True)
            told = True
        if time.time() - t0 > wait_min * 60:
            print(f"{wait_min:g} 分待っても空かなかった＝流していない", file=sys.stderr)
            return 75
        time.sleep(poll)
    f, i = got
    try:
        what = next((Path(c).name for c in cmd if c.endswith((".py", ".js", ".mjs", ".ps1"))), Path(cmd[0]).name)
        (root / f"slot-{i}.json").write_text(json.dumps({"name": name, "what": what, "at": time.time()}, ensure_ascii=False), encoding="utf-8")
        return subprocess.run(cmd, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if low else 0).returncode
    finally:
        f.close()


def selftest() -> int:
    root = Path(tempfile.mkdtemp())
    a, b = acquire(root), acquire(root)
    ok = bool(a and b) and acquire(root) is None and len(holders(root)) == 2  # 3 本目は取れない
    ok &= run("t", 0.0005, [sys.executable, "-c", "pass"], root, poll=.05) == 75  # 空かなければ流さない
    a[0].close()
    ok &= run("t", 1, [sys.executable, "-c", "raise SystemExit(7)"], root, poll=.05) == 7  # 空けば流し、終了コードを返す
    ok &= len(holders(root)) == 1  # 終わったら印が外れる
    b[0].close()
    print("RESULT: OK" if ok else "RESULT: MISSING")
    return 0 if ok else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        return selftest()
    if a[:1] == ["status"]:
        DIR.mkdir(parents=True, exist_ok=True)
        h = holders(DIR)
        print(f"使用中 {len(h)}/{SLOTS}" + "".join("\n  " + x for x in h))
        return 0
    if a[:1] != ["run"] or "--" not in a:
        print(__doc__)
        return 2
    opt, cmd = a[1:a.index("--")], a[a.index("--") + 1:]
    get = lambda k, d: opt[opt.index(k) + 1] if k in opt else d
    if not cmd:
        print(__doc__)
        return 2
    return run(get("--name", "（名前なし）"), float(get("--wait", 60)), cmd, low="--low" in opt)


if __name__ == "__main__":
    raise SystemExit(main())
