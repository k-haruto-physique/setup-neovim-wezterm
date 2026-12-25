# claude/ — Claude Code statusLine

Claude Code 入力欄の真上に出る 2 段ステータスラインの**正本一式**。
（2026-06-18 に旧独立リポ `Repositories/statusline` を本リポへ合体・退役。以降はここが唯一の正本。表示レイヤーは 2026-05-21 に WezTerm addon から Claude Code 内蔵 `statusLine` へ移管済。）

## ファイル

| ファイル | 用途 |
|---|---|
| `statusline.ps1` | **正本スクリプト**（`statusLine.command` から呼ばれる）。`~/.claude/statusline.ps1` へ配置（現状は symlink 切れの実体コピー＝ハッシュ一致。次に編集したら再リンク要 → backlog W1） |
| `agy-statusline.ps1` | **agy（Antigravity CLI）用の変換役**（2026-11-20〜）。agy の `statusLine.command` から呼ばれ、agy の JSON を Claude の形に直して `statusline.ps1` へ渡す＝**表示は Claude と同じ・コードは二重にしない**。下の「agy のステータスライン」 |
| `statusline-spec.md` | **設計仕様**（カラーパレット / アイコン / 数値セマンティクス / データソース / 既知の罠 / 変遷ログ / 技術的負債） |
| `CHANGELOG.md` | 修正履歴（2026-06-15 stdin StreamReader 化バグ修正ほか） |
| `chrome_lock.py` | **Chrome の順番の印**（2026-10-07〜）。🔁 2026-10-08 から `lock.py` の鍵 `chrome` の呼び名（使い方は同じ・札は `~/.claude/state/locks/chrome.json`・古い札＝見込み＋5分） |
| `lock.py` | **印（ロック）の一般形**（2026-10-08〜・セッション運用の見直し）。1つしか無い物（Chrome・Studio のチャンネル・X のアカウント・QGIS・USB への書き込み・作品の版）を順番に使う。`take`／`release`／`status`／`request --urgent`。札＝`~/.claude/state/locks/<鍵>.json` |
| `board.py` | **状態板**（2026-10-08〜）。全セッションに効く「今の状態」（D: の正体・本人のタブ・Studio のチャンネルなど）を値・時刻・書いた人つきで1か所に。`show`／`get`／`set --by`。中身＝`~/.claude/state/board.json` |
| `claims.py` | **返事の担当印**（2026-10-08〜）。本人の返事（スレッド・直下・リアクション・チャット）に動く前に、その返事が指す親の投稿で印を取る＝受け口と端末が二重に動かない。受け口が落とした物（`failed`）だけを端末が拾う。中身＝`~/.claude/state/claims.json` |
| `drive_identity.py` | **D: の見分け**（2026-10-08〜）。家の SSD（`D:/YouTube` と `D:/Videos` の両方）／仕事の USB（ボリューム名＝`~/.claude/state/drives.json`）／無い。結果を状態板の `drive_d` に書く。道具からは `identify()` |
| `session-snapshot.ps1` | **開いている会話の控え**（2026-10-14〜）。ログオンタスク `Claude Session Snapshot`（登録＝`register-session-snapshot-task.ps1`・管理者不要・画面なし）が 2 分おきに、生きている対話セッションの会話 ID・フォルダ・名前を `~/.claude/state/open-sessions.json` に書く。再起動の後の最初の 1 回で前の控えを `open-sessions.prev.json` へ。フォルダごとの前回は `session-history.json`。troubleshooting #32 |
| `restore-sessions.ps1` | **再起動の前の会話を開き直す**（`restore` の本体）。prev を一覧にして `claude --resume` を 1 タブ 2×2 で開く。もう開いている会話は飛ばす。`c`／`-Continue` で、作業中だった会話にだけ続きを頼む |
| `session-common.ps1` | 上の 2 本と `powershell/profile.ps1` の `cc`／`cn`／知らせ が使う共通部品（`.key` には触らない・pwsh 7 と 5.1 の両方で読める） |
| `github_watch.py`・`register-github-watch-task.ps1` | **GitHub の見回り**（2026-12-25〜・本人 GO）。この PC の外（クラウドの Claude・スマホのエージェント・GitHub の画面）からの書き込みに気づく。定期タスク `claude-github-watch`（毎日 12:00・21:00・画面なし・claude を呼ばない）が見て、`~/.claude/state/github_watch/` に控える。下の「GitHub の見回り」 |
| `_state.py`・`test_state_tools.py` | 上の4本の共通部品（排他つきの読み書き）と確かめ（2つのプロセスが同時に取りに来たら片方だけ取れる・`python claude/test_state_tools.py`） |

**起動時の1画面の配線**（2026-10-08〜・本人 OK）: `~/.claude/settings.json` の `hooks.SessionStart` に1本＝`{"matcher": "startup|resume|compact", "hooks": [{"type": "command", "command": "python \"<このリポ>/claude/session_brief.py\""}]}`。全リポ（受け口の `claude -p` も）で起動時に状態板・印・受け口が落とした返事・他リポの依頼・本人待ちが出る。設定は `~/.claude/state/brief.json`（`{"hub": "<ハブのフォルダ>", "routes": ["~/.claude/slack-routes.json", …]}`）。PC を作り直したら、この1本を足して brief.json を置く。

**道具のあとの hook は 1 本**（2026-12-25〜・本人「すべてすすめて」）: `post_tool.py` が、下の「会話の記憶の知らせ」「GitHub の見回り」「返事を日本語に保つ」の道具のあとの分と、取り残されたプロセスの知らせ（`orphans.py`）を 1 回の起動でまとめて出す。`~/.claude/settings.json` の `hooks.PostToolUse` は `{"matcher": "*", "hooks": [{"type": "command", "command": "\"%LOCALAPPDATA% の実際の場所/Python/bin/python.exe\" \"…/claude/post_tool.py\"", "timeout": 10}]}` の 1 つだけ（`python` の別名は起動が 2 倍以上遅いので、入口を直に書く）。戻す時は、`context_guard.py`（引数なし）と `lang_guard.py posttool` を 2 つの項目に分けて書く（変える前の控え＝`~/.claude/settings.json.bak-20261225-hook`）。

**重い処理の流し役**（2026-12-25〜）: `heavy.py run --name <会話の名> --retry 2 -- <命令>`。本数は決めず、CPU の直近 1 分の平均とメモリの残りで、始める時を決める（本人「何本までってきめないほうがいい」「計測も瞬時じゃないほういい」「ギリギリねらってくれるといい」）・**メモリ不足で落ちたら、空くのを待って頭から流し直す**（本人 12/25「メモリぶそくなどPCのスペック問題で止まってしまったばあいも様子見て自動再開するしくみがほしいよね」）。`--retry` は、何度流しても結果が同じ命令にだけ付ける（投稿・送信・データベースへの書き込みには付けない）。1 本が使えるメモリは 12GB まで（`--max`）＝暴走はその命令だけが落ちる。流し役が終われば子も終わる＝取り残しが出ない。`heavy.py status` で使用中とメモリの残りを見る。細かい所は道具の頭の説明。

**PC の重さの記録**（2026-12-25〜）: ログオンタスク `Claude PC Log`（登録＝`register-pc-log-task.ps1`・本人の OK で常駐）が `pc_log.py` で 5 秒ごとに切れ目なく記録する（実メモリ 30MB ほど・記録は 1 日 8MB ほどで 14 日で消える・置き場＝`~/.claude/state/pc-log/`）。見る時は `pc_log.py report --min 60`（まとめと、メモリの持ち主）・`pc_log.py days`（日ごと）。重さの話は、瞬間の値でなくこのまとめでする。

**C: の掃除**（2026-12-25〜）: `clean_c_drive.py`（一覧だけ）→ `--go`（本人が回す）。作り直せる物だけ。

**会話の記憶の知らせ**（2026-10-27〜・本人 GO）: `context_guard.py` を `hooks.PostToolUse` に1本＝`{"matcher": "*", "hooks": [{"type": "command", "command": "python \"<このリポ>/claude/context_guard.py\"", "timeout": 5}]}`。会話の記憶（コンテキスト）が 18万トークン・21万トークンを初めて超えた時に1回ずつ、そのあとは10万進むごとに、Claude に「控えを書く」と知らせる（16万未満に下がる＝要約のあとで印を戻す・窓が20万などで小さい時は 60%・70%・50% と小さいほう）。割合でなくトークン数で見るのは、100万の窓でも自動の要約が 22万〜98万のどこで入るか決まらないため（2026-10-29〜・それまでの 60%・70% では 45回中34回が鳴る前に要約された）。使用率はフックに渡らないので、`statusline.ps1` が `~/.claude/state/ctx/<session_id>.json` に書いた `{used, size}` を読んでトークン数に直す（`used` は実数 `current_usage` から作り直した割合・画面に出ている割合は `shown`＝分母が約 40 万なので使わない・2026-12-25〜・troubleshooting #38）（statusLine の無い `claude -p` では何もしない）。確かめ＝`python claude/context_guard.py selftest` で `RESULT: OK`。**戻し方**＝`~/.claude/settings.json` の `hooks.PostToolUse` のこの1本を消す（`statusline.ps1` の書き出しは残しても害なし・`~/.claude/state/ctx/` は消してよい）。

**GitHub の見回り**（2026-12-25〜・本人「ｏｋ」）: 見る先＝セッション運用のハブの `repos.json` で `"github_watch": {}` の付いたリポ（足す・外すはそこだけ）。未読があると、そのリポの対話の会話に 1 回だけ、`context_guard.py`（上の PostToolUse フック）が 1 行を足す＝**settings.json は変えていない**。Claude は `github_watch.py show` で読み、本人に伝えて `ack` を打つ。今の様子は `python claude/github_watch.py status`・記録は `%LOCALAPPDATA%\claude-github-watch\watch.log`（回ごとの最後に `RESULT:`）。確かめは `selftest`（33 項目・重い時で 50 秒ほど）。手元のリポに残るのは見回り専用の控えの枝 `refs/gh-watch/*` だけ＝`origin/*` は進めない（進めると、ほかの会話の `--force-with-lease` が効かなくなる）。**戻し方**＝①`Unregister-ScheduledTask -TaskName 'claude-github-watch' -Confirm:$false` ②`~/.claude/state/github_watch/index.json` を消す（これで知らせも止まる）③控えの枝も要らなければ、見る先のリポで `git for-each-ref --format="delete %(refname)" refs/gh-watch | git update-ref --stdin`。PC を作り直した時は、ハブを clone して `gh auth login` のあと `pwsh -File claude/register-github-watch-task.ps1`。

**返事を日本語に保つ**（2026-12-14〜・本人「はい」）: `lang_guard.py` を 3 つの場面に 1 本ずつ＝`hooks.PreCompact` に `{"hooks": [{"type": "command", "command": "python \"<このリポ>/claude/lang_guard.py\" precompact", "timeout": 10}]}`・`hooks.PostToolUse` に `{"matcher": "*", "hooks": [{"type": "command", "command": "python \"<このリポ>/claude/lang_guard.py\" posttool", "timeout": 5}]}`・`hooks.Stop` に `{"hooks": [{"type": "command", "command": "python \"<このリポ>/claude/lang_guard.py\" stop", "timeout": 10}]}`。会話の要約（圧縮）が英語で書かれると、そのあとの返事と道具の説明が英語へ流れる（2026-12-14 に記録で数えた＝要約のあとの返事 12 のうち 10 が英語）。決まりを文で書くだけでは止まらなかったので仕組みで止める＝①要約の前に「要約は日本語で」を足す ②道具を使うたびに、道具の説明（description）と前回から増えた返事の文に英語があれば、次の一言の前に知らせる ③ターンの最後の返事が英語なら、日本語で 1 回だけ書き直させる（`stop_hook_active` のときは止めない＝くり返さない）。記録は末尾の 512KB だけ読む（1 回 0.2 秒ほど）。中で失敗しても作業は止めず黙る。見た返事の控えは `~/.claude/state/lang_guard/<session_id>.seen`。確かめ＝`python claude/lang_guard.py selftest` で `selftest OK`（10 項目）・`python claude/lang_guard.py scan <記録の jsonl>` で、その記録のどこで知らせ・書き直しが起きたかを数える。**戻し方**＝`~/.claude/settings.json` の `hooks` から、この 3 本（`lang_guard.py` を含む行）を消す。登録の前の形は `~/.claude/settings.json.bak-20261214-lang_guard` に控えてある（hooks の外は今と同じ）。`~/.claude/state/lang_guard/` は消してよい。

**既定のモデル**（2026-10-28〜・本人「Sonnetでいいよ」「Pro*5 を1週間…もつようなセッティング」）: `~/.claude/settings.json` の `"model"` を `"opus"` → `"sonnet"`（effort は `modelSettings` の `claude-sonnet-5-5`＝high のまま）。重い設計や込み入った調べ物だけ、そのセッションで `/model opus` に切り替える。**戻し方**＝`"model": "opus"` に戻す（起動中のセッションは `/model` で切り替わる）。無人実行のモデルは各リポの `run_*.ps1` の `--model`（life は全部 sonnet）。🔁 2026-11-04 いまの設定は `"opus"` に戻っていて、本人が「opus のまま」と決めた＝**対話の既定は opus**（無人実行は sonnet のまま）。

**バックグラウンドの自動更新**（2026-11-04〜・本人 GO）: `~/.claude.json` の `"autoUpdates"` を `false` → `true`（life の /doctor で止まっているのが見つかった・版は latest の線）。**戻し方**＝`"autoUpdates": false` に戻す（手で上げるときは `claude update`）。

**agy のステータスライン**（2026-11-20〜・本人 11/20「agy にも同等の設定ファイルで組んでほしい」・kanro からの依頼）: agy 1.5.13 には Claude と同じ作りの `statusLine`（command を呼び、JSON を stdin で渡し、stdout を描く・多行と ANSI 色が使える・300ms に 1 回・5 秒で打ち切り・Windows では `cmd /c` 経由）がある。設定は `~/.gemini/antigravity-cli/settings.json`（`~/.gemini/settings.json` ではない）の `statusLine`＝`{"type": "command", "command": "pwsh -NoProfile -NonInteractive -File <このリポ>/claude/agy-statusline.ps1"}`（公式＝antigravity.google/docs/cli/statusline）。agy の JSON は Claude とほぼ同名だが、使用制限が `quota.<bucket>.remaining_fraction`（残り）・effort が `model.effort`・git は `vcs.type` だけ、で違う＝`agy-statusline.ps1` が直す（git の枝と状態は `statusline.ps1` が cwd から自分で読む）。agy には編集行数が無い＝1 段目の末尾（+12 -3）は出ない。**bucket の実名は公式に例（`gemini-weekly`）しか無い**ので、名前に week/7d を含む or 残り 2 日超を 7d・それ以外の最初を 5h に振っている。実物を見て直す＝最後に受け取った JSON は `%TEMP%/claude-statusline/agy-last.json` に残る。**戻し方**＝`settings.json` から `statusLine` を消す（agy の中で `/statusline delete`）か、`/statusline off`。一時的に Claude の物と並べたい時は `"stack_with_default": true`。PC を作り直したら、このリポを同じ場所へ clone してから上の 1 本を足す。

`~/.claude/state/` は PC の中だけの機械の一時情報（git に入れない・控え不要）。`drives.json`・`defaults.json`（Studio・X の既定）は個人の名前が入るので、このリポには書かず PC を作り直したら手で置く（中身の形は各スクリプトの説明）。決まり（いつ使うか）は `~/.claude/rules/core-shared.md`・`core-slack.md`。

## アーキテクチャ

```
Claude Code が JSON を stdin に流す
  → statusline.ps1 がパース
  → 最大 4 行を stdout に出力（縦積み・空行は落とす）
  → Claude Code が入力欄の上に描画
```

更新トリガー（公式仕様）: 新規アシスタント応答ごと / `/compact` 完了時 / パーミッションモード変更時 / vim モードトグル時（300ms デバウンス）。詳細仕様は `statusline-spec.md`。

## 既知の制約

- **コンテキスト残量**は Claude Code stdin 専用値のため外部からは取得不可。
- **週間使用制限残量**は ccusage では取れず、Anthropic 非公開 OAuth (`/api/oauth/usage`) が必要。

## 参考

- [ohugonnot/claude-code-statusline](https://github.com/ohugonnot/claude-code-statusline) — UI デザイン参考
- [ccusage](https://github.com/ryoppippi/ccusage) — 使用データ取得 CLI
