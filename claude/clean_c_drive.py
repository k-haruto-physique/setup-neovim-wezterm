"""C: の、作り直せる物だけを片づける（何も付けなければ一覧だけ・--go で消す＝本人が回す）。

  python claude/clean_c_drive.py        一覧（何も消さない）
  python claude/clean_c_drive.py --go   一覧の物を消す

消す物:
  1. 終わった会話の一時フォルダ（%LOCALAPPDATA%/Temp/claude/s/<番号>）＝3 日書かれておらず、動いている会話の記録にも番号が出てこない物だけ
  2. CapCut のキャッシュ（User Data/Cache）＝CapCut が動いていない時だけ。作品（Projects）には触らない
  3. npm・pip・uv のキャッシュ＝それぞれの公式の命令で消す（使う時に落とし直す）
消さない物（ここでは一覧にも出さない）: 会話の記録・ごみ箱・Google ドライブの一時置き場・動いている会話のフォルダ・リポの中。
ジャンクションはたどらない。
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
GO = "--go" in sys.argv
LOCAL, HOME = Path(os.environ["LOCALAPPDATA"]), Path.home()
SCRATCH = LOCAL / "Temp" / "claude" / "s"
QUIET_DAYS = 3


def measure(root: Path) -> tuple[int, float]:
    total, newest, stack = 0, root.stat().st_mtime, [str(root)]
    while stack:
        try:
            for e in os.scandir(stack.pop()):
                try:
                    if e.is_symlink() or e.is_junction():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    else:
                        s = e.stat(follow_symlinks=False)
                        total += s.st_size
                        if s.st_mtime <= time.time():
                            newest = max(newest, s.st_mtime)
                except OSError:
                    pass
        except OSError:
            newest = time.time()  # 読めない所がある物は「使用中」とみなして残す
    return total, newest


def used_ids() -> set[str]:
    """動いている会話の記録に出てくる一時フォルダの番号。記録が読めない時は例外で止まる（消さない）。"""
    ids: set[str] = set()
    sessions = glob.glob(str(HOME / ".claude/sessions/*.json"))
    if not sessions:
        raise SystemExit("動いている会話の一覧が読めない＝何も消さない")
    rx = re.compile(rb"claude[\\/]+s[\\/]+(\d{12})")
    for f in sessions:
        sid = json.loads(Path(f).read_text(encoding="utf-8"))["sessionId"]
        for t in glob.glob(str(HOME / f".claude/projects/*/{sid}.jsonl")):
            with open(t, "rb") as h:
                tail = b""
                while chunk := h.read(16_000_000):
                    ids |= {m.decode() for m in rx.findall(tail + chunk)}
                    tail = chunk[-64:]
    return ids


def running(name: str) -> bool:
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH"], capture_output=True, text=True, errors="replace").stdout
    return name.lower() in out.lower()


def remove(p: Path) -> None:
    shutil.rmtree(p, onexc=lambda fn, path, e: None)  # 使用中の物は残して続ける


def main() -> int:
    before = shutil.disk_usage("C:/").free
    plan: list[tuple[str, int, Path]] = []
    keep = used_ids()
    for d in sorted(SCRATCH.iterdir()) if SCRATCH.is_dir() else []:
        if not re.fullmatch(r"\d{12}", d.name) or d.is_junction() or d.name in keep:
            continue
        n, newest = measure(d)
        if time.time() - newest > QUIET_DAYS * 86400:
            plan.append(("終わった会話の一時フォルダ", n, d))
    cap = LOCAL / "CapCut" / "User Data" / "Cache"
    if cap.is_dir() and not running("CapCut.exe"):
        plan.append(("CapCut のキャッシュ", measure(cap)[0], cap))
    kinds: dict[str, list[int]] = {}
    for k, n, _ in plan:
        kinds.setdefault(k, []).append(n)
    for k, v in kinds.items():
        print(f"{k}: {len(v)} 個・{sum(v)/1e9:.1f}GB")
    tools = [(n, c) for n, c in (("npm", ["cache", "clean", "--force"]), ("uv", ["cache", "clean"])) if shutil.which(n)]
    print("公式の命令で消すキャッシュ: pip・" + "・".join(n for n, _ in tools))
    if not GO:
        print("（一覧だけ。消す時は --go を付ける）")
        return 0
    for _, _, p in plan:
        remove(p)
    for cmd in [[sys.executable, "-m", "pip", "cache", "purge"]] + [[shutil.which(n), *c] for n, c in tools]:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=180)
            print(f"{Path(cmd[0]).stem}: {'済み' if r.returncode == 0 else '消せなかった（使用中など）'}")
        except subprocess.TimeoutExpired:
            print(f"{Path(cmd[0]).stem}: 3 分で終わらず、やめた")
    left = [p for _, _, p in plan if p.exists()]
    print(f"空き {before/1e9:.1f}GB → {shutil.disk_usage('C:/').free/1e9:.1f}GB・使用中で残った物 {len(left)} 個")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
