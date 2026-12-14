# -*- coding: utf-8 -*-
"""返事が英語に流れたら、その場で日本語に戻させる hook（2026-12-14 作・本人の OK で ~/.claude/settings.json に登録・配線と戻し方は claude/README.md）.

本人 2026-12-14「英語で返答してしまう原因を徹底チェックしなさい」。控え（memory）に 11 回書いても止まらなかった
＝仕組みで止める。1 本で 3 つの場面に使う（引数で選ぶ）:

  python lang_guard.py posttool   PostToolUse（全部の道具）。道具の説明（description）と、前回見たあとの返事の文に
                                  英語があれば、次の一言の前に日本語で知らせる（additionalContext）。英語が無ければ黙る
  python lang_guard.py stop       Stop。このターンの最後の返事が英語なら、止めずに日本語で書き直させる
                                  （decision=block・stop_hook_active のときは止めない＝くり返さない）
  python lang_guard.py precompact PreCompact。標準出力が要約の指示に足される＝要約を日本語で書かせる
  python lang_guard.py selftest   陽性対照と陰性対照
  python lang_guard.py scan <jsonl>  記録 1 本で、どこで知らせ・書き直しが起きたかを数える（陽性対照）

英語の判定: コード（`…`）・URL・パスを除いて、英字 20 字より多く、かな・漢字がそれの 1/4 換算で 3 割未満。
道具の説明は短いので、英字があってかな・漢字が 1 字も無ければ英語とする。
記録（transcript）は末尾の 512KB だけを読む（大きな記録でも速く・道具ごとに走るため）。
"""
import json
import os
import re
import sys
from pathlib import Path

JA = re.compile(r"[぀-ヿ一-鿿]")
LAT = re.compile(r"[A-Za-z]")
TAIL = 512 * 1024
STATE = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".claude" / "state" / "lang_guard"

PRECOMPACT = ("要約は日本語で書く（見出し・箇条・本人の言葉の引用・次の一手まで日本語。コード・ファイル名・コマンドはそのまま）。"
              "要約が英語だと、そのあとの返事と道具の説明が英語へ流れる（2026-12-14 に記録で数えた）。")


def strip_code(text: str) -> str:
    return re.sub(r"```[\s\S]*?```|`[^`]*`|https?://\S+|[A-Za-z]:[\\/]\S+|/[\w./-]+", "", text)


def is_english(text: str) -> bool:
    t = strip_code(text)
    ja, lat = len(JA.findall(t)), len(LAT.findall(t))
    return lat > 20 and ja < 0.3 * (ja + lat / 4)


def is_english_desc(text: str) -> bool:
    t = strip_code(text)
    return bool(LAT.search(t)) and not JA.search(t)


def tail_entries(path: str):
    """記録の末尾の行を JSON にして返す（途中で切れた 1 行目は捨てる）。"""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            f.seek(max(0, size - TAIL))
            data = f.read().decode("utf-8", "replace")
    except OSError:
        return []
    lines = data.splitlines()
    if size > TAIL:
        lines = lines[1:]
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def assistant_texts(entries):
    """(uuid, 文) を順に。"""
    for e in entries:
        if e.get("type") != "assistant":
            continue
        for b in (e.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "text" and (b.get("text") or "").strip():
                yield e.get("uuid", ""), b["text"].strip()


def is_human_turn(e) -> bool:
    """人の発言（道具の結果・知らせ・要約でない user の行）。"""
    if e.get("type") != "user" or e.get("isCompactSummary") or e.get("isMeta"):
        return False
    c = (e.get("message") or {}).get("content")
    if isinstance(c, str):
        return "<task-notification>" not in c
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return False
        return any(isinstance(b, dict) and b.get("type") == "text" for b in c)
    return False


def posttool(payload: dict, state_dir: Path = STATE) -> str:
    """知らせる文（無ければ空）。前回知らせた返事は 2 度知らせない。"""
    found = []
    desc = ((payload.get("tool_input") or {}).get("description") or "")
    if isinstance(desc, str) and desc.strip() and is_english_desc(desc):
        found.append(f"道具の説明「{desc[:40]}」")
    sid = str(payload.get("session_id") or "x")
    mark = state_dir / f"{sid}.seen"
    seen = set(mark.read_text(encoding="utf-8").split()) if mark.exists() else set()
    new_seen = []
    for uid, text in assistant_texts(tail_entries(payload.get("transcript_path") or "")):
        if uid in seen:
            continue
        new_seen.append(uid)
        if is_english(text):
            found.append(f"返事の文「{text[:40]}…」")
    if new_seen:
        state_dir.mkdir(parents=True, exist_ok=True)
        keep = (list(seen) + new_seen)[-400:]
        mark.write_text(" ".join(keep), encoding="utf-8")
    if not found:
        return ""
    return ("🈯 英語が出ています（" + "・".join(found[:3]) + "）。本人への一言・報告・道具の説明（description）は日本語で書く"
            "（全リポ共通の決まり・本人 12-14「英語で返答してしまう原因を徹底チェックしなさい」）。次の一言から日本語に戻す。")


def stop(payload: dict) -> str:
    """書き直させる理由（不要なら空）。"""
    if payload.get("stop_hook_active"):
        return ""
    entries = tail_entries(payload.get("transcript_path") or "")
    start = max((i for i, e in enumerate(entries) if is_human_turn(e)), default=-1)
    texts = [t for _u, t in assistant_texts(entries[start + 1:])]
    if not texts or not is_english(texts[-1]):
        return ""
    return ("最後の返事が英語です（先頭「" + texts[-1][:40] + "…」）。本人は日本語で読む＝同じ中身を日本語で書き直して、"
            "もう一度返事をしてください（道具は呼ばなくてよい）。")


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "precompact":
        sys.stdout.reconfigure(encoding="utf-8")
        print(PRECOMPACT)
        return 0
    if mode == "selftest":
        return selftest()
    if mode == "scan":
        return scan(sys.argv[2])
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        return 0
    try:
        if mode == "posttool":
            msg = posttool(payload)
            if msg:
                sys.stdout.reconfigure(encoding="utf-8")
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}},
                                 ensure_ascii=False))
        elif mode == "stop":
            reason = stop(payload)
            if reason:
                sys.stdout.reconfigure(encoding="utf-8")
                print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    except Exception as e:            # hook の失敗で作業を止めない（知らせを出さないだけ）
        print(f"lang_guard: {type(e).__name__}", file=sys.stderr)
    return 0


def _write_transcript(path: Path, rows) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def selftest() -> int:
    import tempfile
    d = Path(tempfile.mkdtemp())
    tr = d / "t.jsonl"
    human = {"type": "user", "message": {"content": "そのほうよさそうねよろしく"}}
    ja = {"type": "assistant", "uuid": "a1", "message": {"content": [{"type": "text", "text": "進めます。まず NEXT に 1 行書きます。"}]}}
    en = {"type": "assistant", "uuid": "a2", "message": {"content": [
        {"type": "text", "text": "Now I'm reading how print and preview pass the temporary layers, to decide where to add the band."}]}}
    tool_res = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("OK " if cond else "NG ") + name)

    _write_transcript(tr, [human, ja, tool_res])
    p = {"session_id": "s", "transcript_path": str(tr), "tool_input": {"description": "NEXT の頭を読む"}}
    check("日本語だけなら黙る（陰性対照）", posttool(p, d) == "")
    _write_transcript(tr, [human, ja, tool_res, en, tool_res])
    m = posttool(p, d)
    check("英語の返事を知らせる（陽性対照）", "返事の文" in m)
    check("同じ返事は 2 度知らせない", posttool(p, d) == "")
    p2 = dict(p, tool_input={"description": "Read the overlap run log"})
    check("英語の道具の説明を知らせる", "道具の説明" in posttool(p2, d))
    check("日本語の説明に英語の名前が混じっても黙る",
          posttool(dict(p, tool_input={"description": "check_work_flow.py を流す"}), d) == "")
    check("コードと名前だけの文は英語と見ない", not is_english("`temp_layers.label_band()` を足した（`BAND_MM = 2.5`）"))
    _write_transcript(tr, [human, ja, tool_res, en])
    check("最後の返事が英語なら書き直させる", "英語" in stop({"transcript_path": str(tr)}))
    check("書き直しの途中（stop_hook_active）は止めない", stop({"transcript_path": str(tr), "stop_hook_active": True}) == "")
    _write_transcript(tr, [human, en, tool_res, ja])
    check("最後が日本語なら止めない", stop({"transcript_path": str(tr)}) == "")
    check("要約の指示は日本語", JA.search(PRECOMPACT) is not None)
    print("selftest", "OK" if ok else "NG")
    return 0 if ok else 1


def scan(path: str) -> int:
    """記録 1 本を頭から読み、道具のたびに posttool が知らせたか・ターンの終わりに stop が止めたかを数える。"""
    import tempfile
    d = Path(tempfile.mkdtemp())
    rows = []
    notes = stops = tools = 0
    first = None
    with open(path, encoding="utf-8") as f:
        for ln in f:
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            if is_human_turn(e) and rows:
                tr = d / "t.jsonl"
                _write_transcript(tr, rows[-400:])
                if stop({"transcript_path": str(tr)}):
                    stops += 1
            rows.append(e)
            if e.get("type") == "assistant":
                for b in (e.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        tools += 1
                        tr = d / "t.jsonl"
                        _write_transcript(tr, rows[-400:])
                        m = posttool({"session_id": "scan", "transcript_path": str(tr), "tool_input": b.get("input") or {}}, d)
                        if m:
                            notes += 1
                            first = first or m[:120]
    print(f"道具 {tools}・知らせ {notes}・ターンの終わりの書き直し {stops}")
    print("最初の知らせ:", first)
    return 0


if __name__ == "__main__":
    sys.exit(main())
