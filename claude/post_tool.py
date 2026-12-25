"""道具のあとの hook の入口（PostToolUse・1 本だけ）。

2026-12-25 まで context_guard.py と lang_guard.py を別々に起こしていた。Python の起動だけで 1 回 0.7〜1.5 秒かかるので、1 回にまとめた。
中でどれかが失敗しても、ほかの知らせと道具は止めない。

  python claude/post_tool.py selftest
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def context(data: dict) -> str:
    import context_guard as g
    sid = data.get("session_id") or ""
    if not sid or not g.CTX_DIR.exists():
        return ""
    if int(time.time()) % 50 == 0:
        g.sweep(g.CTX_DIR)
    return "\n".join(m for m in (g.check(g.CTX_DIR, sid), g.github(data, sid)) if m)


def lang(data: dict) -> str:
    import lang_guard
    return lang_guard.posttool(data)


def orphan(data: dict) -> str:
    if data.get("agent_id"):
        return ""  # サブエージェントの中では出さない（本体に届かない）
    import orphans
    return orphans.notice()


def collect(data: dict, parts) -> str:
    out = []
    for f in parts:
        try:
            m = f(data)
        except Exception as e:  # noqa: BLE001 — hook の都合で道具を止めない
            print(f"post_tool {f.__name__}: {type(e).__name__}", file=sys.stderr)
            continue
        if m:
            out.append(m)
    return "\n".join(out)


def selftest() -> int:
    def boom(_):
        raise ValueError
    ok = collect({}, [lambda d: "a", boom, lambda d: "", lambda d: "b"]) == "a\nb"
    print("RESULT: OK" if ok else "RESULT: MISSING")
    return 0 if ok else 1


def main() -> int:
    if "selftest" in sys.argv:
        return selftest()
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        return 0
    msg = collect(data, [context, lang, orphan])
    if msg:
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
