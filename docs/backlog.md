# バックログ（GO ゲート回収用）

セッション開始（`hi`）時に**必ず読む**未完タスク・仕様書の単一台帳。
troubleshooting / memory に「残タスク」が散らばるのを防ぐ集約点。**完了したら CLOSED へ落とし、起点ファイル（#番号 / memory）にも反映**する。

最終更新: 2026-09-29（Claude ペインのコピー不調＝WezTerm 上流バグと確定・`Ctrl+Shift+Y` 追加・B18 実機確認で CLOSED。**OPEN 2 件**＝B16 実機確認・B17 旧 4 段機構の物理削除）。2026-10-01: **B19（PC が壊れても立て直せるように）を追加し、同日 README に復旧の入口を足して CLOSED＝OPEN 2 件**。同日、B16 実機確認・B17 旧 4 段の削除も CLOSED＝**OPEN 0 件**。同日夜 B20（Slack のメンションの受け口）を追加し、稼働を確かめて CLOSED＝**OPEN 0 件**。⑦ ブランチ名は W7 へ。2026-10-05: **B21（Gemini CLI が個人向け終了で止まった → Antigravity CLI へ移る）を追加し、同日 `agy` の導入・ログイン・画像の相談まで確かめて CLOSED＝OPEN 0 件**。2026-10-14: **B22（Windows Update の再起動とセッションの開き直し）を追加＝OPEN 1 件**。同日夜 **B23（メモリ不足とローカル LLM）を追加＝OPEN 2 件**。10/15 **B24（受け口の拾い直しの権限）を追加＝OPEN 3 件**。10/19 **B24 を CLOSED＝OPEN 2 件**。10/20 W1・W5 を更新（statusline の eff に ultracode のオンオフを出す・OPEN は 2 件のまま）。2026-12-25: **B23 を CLOSED・B22 は W8 へ・受信箱から B25〜B28 を追加＝OPEN 5 件（B25〜B29・どれも本人の一言待ち）**。

---

## 🔴 OPEN（未完・要対応）

| # | タスク | 状態 | 次の一手 | 起点 |
|---|---|---|---|---|
| B25 | **受け口の短い返事の日本語監査を 1 回までにするか** | 2026-12-25: 受け口が 👀 だけで黙る件は直した（#37）。残る遅さの一部は監査＝1 回 80〜230 秒を、数行の返事にも直す所 0 まで回している（12/24 は 3 回ずつ） | 本人の一言: 数行の返事だけ「1 回かけて、指摘を直したらそのまま返す」にしてよいか（全リポ共通の決まり core-work 14 を緩めるので勝手に変えない）。OK なら `slack/listen.py` の `build_prompt` に 1 行足す | 受信箱 SETUP-036・troubleshooting #37 |
| B26 | **C: の一時ファイルの整理** | 2026-12-25 本人「あとは各自のいらないデータドライブ占用してるものやキャッシュも削除してほしい」。測った分: Claude の一時フォルダ 59.7GB（動いている会話 2 つと、その前の回の物がほとんど）・CapCut のキャッシュ 2.8GB・uv 2.5GB 以上・ごみ箱 6.5GB・会話の記録 20.1GB | 済み: 自分の分（`claude/clean_c_drive.py --go` を本人が流した・CapCut と終わった会話の一時フォルダ・pip・npm）と、動画のリポ 1 つの 21.2GB ＝C: の空き 165 → 220GB。uv のキャッシュは 3 分で終わらず残っている。残り: 写真の動画のリポと QGIS の 2 リポの返事待ち（受信箱で依頼済み）。ごみ箱と会話の記録は、本人に聞いてから | 受信箱 SETUP-037 |
| B27 | **Chrome の「⌛Claude グループ」の消し忘れを知らせる hook** | 道具はハブにある（`chrome_claude_groups.ps1 list`）。全リポの `~/.claude/settings.json` に hook を 1 本足すことになる | 本人の OK → タブを閉じる道具（`tabs_close_mcp`）の後だけ `list` を回し、残っていれば知らせる形で作る。戻し方は `claude/README.md` へ | 受信箱 SETUP-008 |
| B28 | **Claude Duet とつなぐ** | 別のリポのセッションが調べた分では、Claude Code とつなぐ公式の設定は無い。近い物は Remote Control（もう入っている）とクラウドのセッション | 本人に「Duet で何をしたいか」を聞いてから決める | 受信箱 SETUP-035 |
| B29 | **`python` の別名を切る** | 2026-12-25 の実測: 別名は 1 回 1.5 秒、次の入口（`Python/bin`）なら 0.7 秒。hook が道具を使うたびに 2 回起こす | 本人が 設定 → アプリ → アプリ実行エイリアス で `python` をオフ → 新しい端末で `where.exe python` の先頭が `Python/bin` になったか、hook が動くかを見る | troubleshooting #40・#39 |

---

## 🟡 WATCH（潜在リスク・今は無対応でよい）

| # | 項目 | なぜ今やらないか | いつ顕在化するか |
|---|---|---|---|
| W1 | **statusline symlink 切れ** | `~/.claude/statusline.ps1` は symlink ではなく実体ファイル。**2026-10-20 の ultracode 追従でも repo 正本 → 実体へ手動コピーし、ハッシュ一致を確認済**（写す前に実体が HEAD と同じ＝実体側だけの手直しが無いことも確認。表示は最新） | **repo 側 `claude/statusline.ps1` を編集するたび**に手動コピーが要る。symlink 再リンクは `New-Item -ItemType SymbolicLink` が **管理者権限を要求して失敗**（2026-08-20 実測）＝管理者 PowerShell を開ける時にだけ解消可能。それまでは編集後コピーで運用 |
| W2 | **ペイン入力不能（修飾キー stuck）** | 2026-07-02 発生・原因確定（修飾キーの key-up 取りこぼし）。**コードでは直せない**（WezTerm×Windows 積年の既知問題・設定フラグ無し）。運用回避で足りる | 固まったら **Ctrl/Shift/Alt/Win を 1 回タップ**で復活。予防は「修飾キー押したまま Alt+Tab しない」。詳細 troubleshooting #12 |
| W3 | **ペイン入力不能（Claude TUI 描画 wedge）** | 2026-07-03 発生・W2 とは別種（修飾キータップで直らない）。特定 Claude ペインが "Esc to cancel" オーバーレイで wedge。**遠隔修復不可を実証**（send-text は Claude TUI に届かず・zoom-pane は mux CLI をデッドロックさせた）。頻発申告あり | 復旧は**ユーザー直接操作**: クリック→`Esc`×1-2→`Ctrl+C`→最終手段 `claude --continue`（会話復元）。`get-text` にオーバーレイが見えたら W3 確定。詳細 troubleshooting #13 |
| W4 | **statusline ◒ F5（Fable5 週間制限）セグメントが休眠中** | 2026-07-21 前方互換で実装済。だが Claude Code 2.1.216 の statusLine payload は `rate_limits` に `five_hour`/`seven_day` しか載せず（claude.exe 実体で確定）、Fable5 週間制限（内部 `seven_day_overage_included`）は転送されない＝**現在は非表示**。今すぐ出すには自前ポーラー要（不採用） | Claude Code 更新で payload に premium-weekly キーが載れば**自動点灯**（作業ゼロ）。更新後に `◒ F5:xx%` が出るか目視。載らないまま欲しくなったら usage ポーラーを再検討。詳細 `claude/statusline-spec.md`「前方互換」 |
| W5 | **statusline の ultracode 検出が claude 内部実装に依存** | 2026-08-20 に **transcript の `ultra_effort_enter`/`ultra_effort_exit` attachment レコード**方式へ置換。**2026-10-20 に 2.1.284 の仕様変更（ultracode が effort とは別のオンオフに）へ追従**＝表示は `◇ eff:<段>+ultracode`、判定は transcript を前から追う形（`/effort` の新しい文言・圧縮の保留・人のプロンプト行）＋xhigh 非対応モデルの表＋読んだ所までの控え（差分読み）。2.1.304 の本体で確かめ、実 transcript の再生（切った写し 1,771 か所・伸ばす再生 1,447 回）と合成 約 500 件で検証済。依存している内部実装は (a) attachment レコード (b) `/effort` の文言（2.1.286 で一度変わった）(c) 本体 `Zgt` の xhigh 非対応の表。残るのは主に、stdout の残らない切り替え（Remote Control・作業中に打った `/effort`）で次のプロンプトまで 1 ターン遅れること。**失敗方向は `+ultracode` 無しへの縮退**で、嘘の ON はまれな並びだけ | 次回の全体監査で claude.exe 実体に対し (a) `"attachment":{"type":"ultra_effort_` (b) `/effort` の結果の雛形（`Ultracode on (this session only)`・` · Ultracode on`・`Current effort level:`）(c) `Zgt` の表 が生きているか再確認。変わっていたら直すか検出を撤去。詳細 `claude/statusline-spec.md`「effort セグメントと ultracode 検出」 |
| W6 | **WezTerm のコピーモード／マウス選択が、出力中のペインで消える** | WezTerm 本体のバグ（`overlay/copy.rs` の `update_search()` が、出力のたびに選択を消す）。設定では直せず、2026-09-29 時点の `main` も未修正。回避策（Claude の `/copy`・`Ctrl+Shift+Y`）で足りる | 上流 [#8037](https://github.com/wezterm/wezterm/pull/8037)（#7984 の修正案）がマージされ、リリースに入ったら WezTerm を更新する。作業中の Claude のペインで `Ctrl+Shift+X` の選択が保てれば、`Ctrl+Shift+Y` は予備に格下げ。詳細 troubleshooting #30 |
| W7 | **Codex 内蔵の `git-branch` が出ない** | 2026-10-01 実測（0.154.0）: 設定には入っているのに、最初のやりとりの後・190 桁のペインでも最下行に出なかった。リポ名（`project-name`）は出ており、ブランチもほぼ master だけなので実害は小さい | Codex を更新したら、Codex のペインの最下行にブランチ名が出るかを見る（`wezterm cli get-text` で読める）。出ないまま要るなら、`status_line` の項目名を Codex の版の定義で確かめ直す。`Codex/statusline-spec.md` |
| W8 | **`restore` を本番で使ってみる（旧 B22）** | 2026-12-25: 段取り（開く順・2×2 の割り方・フォルダ）は `-Again -DryRun` で最後まで通った。設定（`IsExpedited`=0）の後、System ログに残っている 10/31〜12/25 で、平日 8:00〜16:30 の再起動は 0 回。12/20 の起動の後は使われていない。試しに開くと本物の会話が立ち上がってメモリを食うので、わざとは試さない | 次に再起動した時、「↺ … restore」の知らせから `restore` → Enter で実際にペインが開くかを見る。開かなければ troubleshooting #32 |
| W9 | **公開の履歴に、仕事のリポの名前が 1 か所残っている** | troubleshooting #24 に 2026-09-15 から書いてあった。今の版は 2026-12-25 に伏せた。履歴から消すには force push（全部の履歴の書き換え）が要る | 本人が消したいと言った時だけ |
| W10 | **Defender の除外と、動画作りの GPU 化の効き目** | 2026-12-25 15:10 に本人が除外を実行＝Defender の CPU は約 15% → 平均 9%。絵の計算と書き出しの GPU 化は、見本（`gpu/`）を付けて動画のリポと QGIS の 2 リポへ依頼した | 各リポの GPU 化の返事が来たら、CPU 全体を測り直す。除外を広げる（Python 本体・Git・QGIS）のは、それでも重い時だけ・troubleshooting #40 |
| W11 | **外付け SSD（D:）の読み書きのやり直し** | 2026-12-23〜25 に、読み書きのやり直し（disk 153）が 28 件・接続のリセット（UASPStor 129）が 12 件。少なくとも 12/24 17 時台以降の分は D: の物。ファイルの傷の印は無く、健康の表示も正常＝ケーブルや差し込み口の緩みもありうる | 2026-12-25 16:14 に本人がつなぎ直した（直後の読みは 327MB/秒・やり直しとリセットは 0 件）。ここから数日、件数を見る。0 のままなら閉じる。続くなら、大事な物の写しをもう 1 か所に作り、SSD の交換を考える。見方＝System ログの disk 153・UASPStor 129 を日ごとに数える |
| W12 | **メモリの増設（16GB → 32GB）** | 本人 2026-12-25「我慢してつかうのがとくさくかな」＝今は買わない。実メモリの空きは平均 4GB 前後で足りている。差し込み口は 2 つで空き無し＝入れ替え（ノート用 DDR4-3200・1.2V）・上限 32GB | 重い日の `pc_log.py days`（常駐の記録・2026-12-25〜）で、空き 1GB 未満の時間が目立つ時。1〜2 週間たまったら見る。まず 16GB を 1 枚だけ替えて 24GB にする手もある |

---

## ✅ CLOSED（直近クローズ・履歴）

| 日付 | タスク | 確定根拠 |
|---|---|---|
| 2026-12-25 | **B30 CPU のクロックが基準の 65% に張り付いていた** | 本体の Control Center が「オフィス モード」だった。本人が「パフォーマンス モード」に替え、クロックは 65% → 100〜122%、CPU の使用は 94〜100% → 49〜91%（1 分ごとの平均・troubleshooting #40） |
| 2026-12-25 | **B23 PC のメモリ不足と、GPU のローカル LLM** | メモリ: MCP の置き場の整理とデスクトップアプリの停止（#34）に加え、12/24 に本人がページファイルの上限を 32GB へ上げた（`docs/c-drive-cleanup.md`）。ローカル LLM: `usage.jsonl` で 10/14〜12/13 に 560 件・約 183 万トークンを読ませていた。使った日は 10 日で、11/5（337 件）と 12/7（205 件）のまとめ仕事がほとんど＝毎日は使われないが、まとめ読みでは効いている。使わない間は何も食わないので、このまま残す |
| 2026-12-25 | **受信箱の未返事 33 件の片づけ** | 仕事用の受け口に #qgis-04 を足した・受け口が 👀 だけで黙るのを直した（#37）・返事の先頭のメンションを受け口が付ける・会話の記憶の知らせの数え方（#38）・ページファイルの記述・復旧の入口に `gen_rules.py`・「エージェントを選ばない」の節（`AGENTS.md` は指すだけにし、Codex だけ違う所は `Codex/README.md` へ）・12/2 からの未 push を点検して push。本人の一言が要る物は B25〜B28 |
| 2026-10-19 | **B24 Slack の受け口の拾い直しを、いつものワークスペースでも効かせる**（＋ピン止め・本人「足すほうこうで」） | 本人が投稿役に `channels:history`・`groups:history`・`pins:write` ほか計 13 個を足して入れ直し（ユーザートークンの欄に入れかけた `admin` ほかは消した）。鍵は変わらず。`listen.py --catch-up-dry 18` が 0 件で読めた・`conversations.history` が ok・`post.py --pin` を足し #p99 のローカル LLM の投稿を留めた |
| 2026-10-15 | **Codex を休眠にした**（10/08 の「⑤外していい」を、本人「codexはまたいつか使う可能性もなくはない」で、消さずに止める形に） | ログオンタスク `Codex Remote Control`・`Codex Tab Bar Status` を無効にし、動いていた pwsh と `codex.exe app-server` を終了（残り 0 を確認）。`hi` の手順 9 を「休眠中＝起動しない」に、ハブの決まり（core-cross 8・入口の skill の一覧）を「休眠中＝頼まない」にして写しを作り直した。デスクトップアプリは 10/14 に停止済み。戻し方は `Codex/README.md`「休眠と再開」 |
| 2026-10-05 | **B21 Gemini CLI のセットアップをやり直す → Antigravity CLI（`agy`）へ移った** | 別のリポのセッションの `gemini -p` が `IneligibleTierError` で停止。公式ブログで、**個人向けの Gemini CLI は 2026-06-18 に終了**（入れ直しでは戻らない）と確認し、無料の個人アカウントでも枠のある後継 `agy` に決めた（本人「全部よろ」）。インストーラは中身を読んで確認したが、実行は自動モードが「外から取ってきたコード」として止めた → **本人が `!` で実行**して `agy` 1.2.16 を導入（ユーザーの PATH にも追加）→ 本人が `agy` で Google にログイン（ブラウザに出たコードをターミナルへ貼る）→ Claude が `agy -p` で返事（11.6 秒・Gemini 3.8 Flash・`~/.gemini/GEMINI.md` が効く）と、`@bot-icon.png` で**画像の説明が正しい**ことを確認 → 本人の了解で `npm uninstall -g @google/gemini-cli`。全リポ共通の `~/.claude/CLAUDE.md` に「Gemini に相談するとき」を足した（`gemini -p` → `agy -p`・画像は `@ファイル名`）。#31 |
| 2026-10-01 | **B20 Slack のメンションの受け口（`slack/listen.py`）を動かす** | 本人が再インストール（許可）とアプリの鍵の発行 → 鍵を資格情報マネージャー `claude-slack-app` へ → `listen.py --check` が RESULT: OK（投稿役の権限 4 つ）→ `install-listen.ps1` でタスク `claude-slack-listen` 登録（Running・Interactive）→ 新設のチャンネルでのメンションに 23 秒で返事・👀 → ✅（20:56）。Event Subscriptions は当初 Off のままだった＝**Chrome の自動翻訳でイベント名 `app_mention` が日本語に置き換わり、保存が「Hmm, something's gone wrong」で落ちていた**（2 つのセッションの同時編集も重なった）。原文表示に戻して保存して通った。落とし穴は `slack/README.md`「困ったとき」へ（`4ed410d`）。後片付けは人生管理の非公開リポのセッション |
| 2026-10-01 | **B16 Codex ステータスのタブバー表示を実機確認 / B17 旧 4 段ペインの仕組みを削除** | ②（古い 4 段ペインが作られない）④（0xc0000142 は 9/28 以降 0 件・System ログ ID 26）は Claude が確認。③⑤⑥①は本人が確認。① の確認中に「`Ctrl+Shift+N` の Codex は 1 タブなのでタブバーごと消え、使用制限が見えない」と分かり、本人が案 A を選んで Codex のあるウィンドウだけ 1 タブでもバーを出すようにした（`0ba66de`）。⑦ ブランチ名は出ない → W7。B17: `Codex/session-status.ps1`・`install-session-status.ps1`・`hooks.json`・`test-session-status.py`・`statusline.ps1` を git rm し、`Codex/README.md`・`statusline-spec.md`・`CHANGELOG.md`・`AGENTS.md`・`README.md` を整理。#29 |
| 2026-10-01 | **B19 PC が壊れても立て直せるようにする** | 本人の判断で、普段の控え＝人生管理の非公開リポ／本当に大事な物＝自宅の外付け SSD にも。控えを取る仕組みと戻し方は、その非公開リポの `.pc_backup/README.md`（秘密は伏せ字）。このリポの `README.md` 冒頭に「PC が壊れたとき（復旧の入口）」を足し、`CLAUDE.md` のドキュメント map に `slack/`（投稿役の戻し方）を載せた。外付け SSD はドライブ文字だけで決めない旨も README に書いた |
| 2026-09-29 | **B18 `Ctrl+Shift+Y`（ペインの写しを nvim で開く）** | ユーザーが実機で「nvim では問題なくコピーできた」と確認。作業中の Claude のペインでコピーモードが点滅・コピー不能になるのは WezTerm 本体のバグ（上流 #7984）で、Claude の再起動でも直らない。回避策は `/copy` と `Ctrl+Shift+Y`。上流の修正は W6 で見張る。#30 |
| 2026-09-15 | **B14 ブリッジの送り先があいまいな時は送らない** | ユーザーが (b) を選択。`Select-BridgeTarget`（`bridge-common.ps1`）で候補が 2 つ以上なら exit 6 にし、`-ThreadId`／`-ClaudePid` で指定させる。単体テスト（0/1/2 件）と、`ask-claude.ps1` の結合テスト（テスト用の場所で、実在セッション 2 つを指す仮の起動記録）で確認。`Codex/README.md` |
| 2026-09-15 | **B15 受信箱の真正性（許可した会話だけ受け付けるか）** | ユーザーが (a) 今のままを選択。許可制は導入せず、ブリッジ経由の破壊的・外部送信の操作は Claude がユーザーに確認する運用を続ける（`CLAUDE.md`・`~/.claude/CLAUDE.md`）。検証に使える情報（ファイル所有者・プロセスツリー）は `Codex/README.md` に記録済み |
| 2026-09-15 | **B13 Codex の実効サンドボックスと docs の食い違い** | `~/.codex/config.toml` は `workspace-write` + `auto_review`、docs は `danger-full-access` と記載していた。ユーザーの「どちらでもいい、お互いにやりやすい運用で」を受けて、実際の設定を正とし、`Codex/runtime.toml`・`Codex/README.md`・#17 を合わせた。ブリッジは Temp 配下で動作確認済み。#27 |
| 2026-09-14 | **B12 Codexシム経由のスマホ表示** | CLIの共有サーバー経由resumeを実測済み。ユーザーがスマホに現在の会話が「表示されてる」と確認。#22 |
| 2026-09-14 | **B7 WezTermのGPU高パフォーマンス固定** | ユーザーが「b7ok」と完了を確認。既定OpenGLでの運用を継続。#14 |
| 2026-09-14 | **B11 CopyModeの黄背景強調・表示安定性** | ユーザーが実機状態を「概ね問題なさそう」と確認。再発時は#21を起点に再開する |
| 2026-09-14 | **B9 Codex再起動後の表示・確認なし実行** | 現在のセッションでnever + danger-full-accessを確認。表示設定も一致し、ユーザーが概ね問題なしと確認。#17〜#20 |
| 2026-09-14 | **B8 WezTermのPowerShell反映** | 稼働中WezTerm直下のシェルはpwsh -NoLogo。新規PowerShellでrepo/v/usage/remoteを認識し、ユーザーが概ね問題なしと確認。#15 |
| 2026-09-14 | **B10 Codex CLIの自動Remote Control接続** | デスクトップ側OFF、共通起動スクリプトへPowerShell codexとCtrl+Shift+Nを統一。タスクRunning/RPC connected、PTYの新規thread起動とcwd/モデル/YOLO、回帰8件確認。既存CLIは次回起動/resumeで移行。**罠: 関数追加（11:25）より前に開いたpwshで `codex` を打つと素のexeが起動し共有サーバーに乗らない＝スマホに出ない**（14:49 実測: PID 16204 が `--remote` 無し）。古いシェルは `. $PROFILE` か新規タブで。troubleshooting #22 |
| 2026-09-14 | **Codex分割時の配置修正・shortcuts案内非表示** | 各owner直下に表示2個を移動。幾何照合による自動修復と表示選択時の分割対象修正、GUIなし9件成功。shortcutsの無効化設定を反映（既存CLIは次回起動時）。troubleshooting #19 |
| 2026-09-14 | **Codex並列表示をセッションごとに自動追従（W6解消）・スキル警告修復** | PID・ペイン・thread UUIDで結合し、タイトルとSessionStart/Endで起動/再開/終了を追従。同cwdの異なるモデル2セッションの独立表示、GUIなし8件の回帰確認。Excelスキルの不正アイコンパスを修復し5リポジトリのskills/listエラー0。詳細 troubleshooting #19 |
| 2026-09-14 | **再開後のCodexステータス欠落・旧表示タブ残留を復旧** | 旧SessionId固定の表示だけが別タブに残っていた。現在のCodex下端へ表示を作り直し4行を確認、旧表示ペインを終了。タブ閉じるボタンとタブ/ペイン終了キーを明示。troubleshooting #18 |
| 2026-09-14 | **Codex 4段ステータスを同一WezTermウィンドウへ統合** | 内蔵 `[tui].status_line` は項目を横1行に並べる仕様のため `[]` で非表示化。WezTerm `pane:split` の5セル固定ペインでClaude同等の4段表示を常駐させる。詳細 troubleshooting **#18** |
| 2026-09-11 | **Codex 自動承認 + Remote Control 自動起動** | `~/.codex/config.toml` に `approval_policy = "on-request"` + `approvals_reviewer = "auto_review"`。Windows ログオンタスク `Codex Remote Control` から localhost 限定 app-server を常駐起動し、タスク `Running`・`127.0.0.1:14567` Listen・`/readyz` HTTP 200 を確認。公式ラッパー2種のWindows失敗は troubleshooting **#17** に記録 |
| 2026-07-16 | **B6 再決着: Remote Control 自動接続を `settings.json` に一本化＋WezTerm 既定シェルを pwsh 化** | 同日朝の実装（下行 `3d9475b` の `claude` ラッパー）は **一度も発火していなかった**。原因: `wezterm.lua` に `default_prog` が無く既定シェルが **cmd.exe**（プロセスツリー実測: wezterm-gui → cmd.exe ×6 → claude ×5・pwsh 皆無）→ `$PROFILE` の dot-source 機会が無く、**B5(06-18) 以来 `repo`/`v`/`vrepo`/`kanro`/`remote`/`usage` も全部死んでいた**（README の「cmd.exe は使用しない」宣言とも矛盾）。**是正 3 点**: ① `wezterm.lua` に `config.default_prog = { "pwsh.exe", "-NoLogo" }`（`-NoProfile` 厳禁）② `~/.claude/settings.json` に `"remoteControlAtStartup": true` ③ `claude`/`claudeplain` ラッパーを撤去（正本を 2 箇所に割らない・`remote` は名前付き起動用に存続）。**② の裏取り**: 公式 docs はトグル存在のみでキー名非公開 → claude.exe 2.1.211 の実体から zod スキーマ `remoteControlAtStartup: "Start Remote Control bridge automatically each session"` と起動判定 `Bg = !(…) && !CLAUDE_CODE_REMOTE && (At \|\| U0e())`（`At`=フラグ / `U0e()`=設定）を確認＝**毎回 `--remote-control` と等価・起動経路に非依存**。**検証**: 独立プロセス起動の子が cmd.exe → **pwsh.exe** に変化／dot-source 後の関数に `claude` 無し・`claude` は exe に解決。**残**: 稼働中 WezTerm には乗らない＝完全再起動待ち（**B8**）。詳細 troubleshooting **#15 / #16** |
| 2026-07-16 | ~~B6 方針変更: Remote Control を既定 ON（全セッション）＋セッション名を当日 8 桁日付に~~（**同日中に上行で supersede**。実装自体が cmd.exe 環境で不発だったうえ、ネイティブ設定キーが存在したためシェル層の実装ごと撤去） | ユーザー判断「どれを起動しても remote-control になるように」＝2026-07-02 の B6 決着（手動のみ）を**撤回**。`powershell/profile.ps1` に `claude` ラッパーを追加し、対話起動時のみ `--remote-control --remote-control-session-name-prefix <yyyyMMdd>` を自動付与（例 `20260716-graceful-unicorn`）。**実機 `claude --help`（2.1.211）でフラグを裏取り**。`-p/--print`・`mcp` 等サブコマンド・`--remote-control` 指定済みは素通し（対話専用フラグのため）。退避路に `claudeplain`。`remote <名前>` は `20260716-<名前>` へ。**注意: Remote Control はローカル PC が動き続ける前提＝Windows 更新の再起動ではセッションは終わる**（消失対策は push の徹底。復帰は `--continue`・2.1.200+）。settings.json の該当キー名は公式非公開のため `/config` でなく検証済みフラグで実装 |
| 2026-07-06 | **WebGpu GPU ブロック（07-03 追加・未コミット）を不採用・削除** | 8 次元監査の stability 次元で上流裏取り: 凍結 2 種（#12/#13）はどちらも GPU 非起因＋WebGpu は同型環境（Optimus/NVIDIA）で入力ラグ #4278・透過破損 #4502・G-SYNC 誤発動 #7611 の報告。代替は B7（Windows 設定でアダプタ固定）。詳細 troubleshooting **#14** |
| 2026-07-06 | **リポジトリ公開化 + LICENSE 追加** | 監査 critic 指摘（docs は「公開」前提・実態 PRIVATE の矛盾）→ ユーザーが公開を選択。MIT LICENSE を root に追加し `gh repo edit --visibility public` 実施。secrets スキャンはゼロ確認済 |
| 2026-07-06 | **監査 findings 一括是正（確定 19 件中 auto 適用分）** | `hi` フック現行化（backlog 欠落・OPEN 報告指示なし）/ MEMORY.md の幻残タスク 3 行 / usage の NO_COLOR セッション漏れ / Shift+Click 誤爆経路封鎖 / keybinds.md（デフォルト宣言の虚偽・Ctrl+Shift+Space 誤記・open-path とPS 関数の未掲載）/ README（setup.md 壊れ参照・構成図陳腐化）/ CLAUDE.md（markdown.lua 説明・usage-log 説明）/ #12 をウィンドウ単位表現に補正 / nvim/.gitignore に spell/ 追加 |
| 2026-07-02 | B2 open-path-in-nvim GUI 実機確認 | GUI 実機で **Ctrl+Shift+O が nvim で開くのを確認**（本命・IME 無関係）。Ctrl+Click は当初無反応（プレーンクリックが既定 `CompleteSelectionOrOpenLinkAtMouseCursor` で開く＝誤爆源）→ `mouse_bindings` を明示追加し **Ctrl+Click=OpenLink / プレーンクリック=選択のみ / Ctrl+Down=Nop**（WezTerm 公式レシピ）。再確認で Ctrl+Click 開く・プレーンクリック開かずを確定 |
| 2026-07-02 | B6 Remote Control 採否 | ユーザーが (b) を選択。`powershell/profile.ps1` に手動起動の **`remote` 関数**を追加（公式フラグ `--remote-control [name]` を `claude --help` で裏取り）。全セッション自動 ON はせず、必要時のみ手動起動する方針で決着 |
| 2026-06-18 | MCP /doctor の 3 件 timeout（#10） | 当日初回コールドで postgres 644 / playwright 635 / notion 392ms。MCP ログ実測で sub-second 確認 |
| 2026-06-18 | 旧 statusline 独立リポを本リポへ合体（`b4e93ae`） | `claude/` に script＋`statusline-spec.md`＋`CHANGELOG.md`＋`README.md` を集約。旧リポの古い ps1 は破棄。**旧リポ実体 `Repositories/statusline` は物理削除済（2026-06-18・全内容吸収後）** |
| 2026-06-18 | B4 treesitter C compiler（#7） | gcc 16.1.0 が PATH・nvim も `executable('gcc')=1`・**treesitter パーサ 27 個コンパイル済**（sql/python/lua/markdown 含む。パーサ生成は gcc 成功が前提）。`:checkhealth` の C compiler ✅ 相当を headless で確定 |
| 2026-06-18 | B3 dadbod 可視（#9） | psql 18.3 が PATH・pgpass 無人接続成功・kanro_db = **587 テーブル/15 スキーマ**（psql と MCP で二重確認）。`vim.g.dbs`=kanro_db(postgres@)・`:DBUI` 存在・dadbod 3 プラグイン実体あり。GUI ツリー目視を除き全層検証済 |
| 2026-06-18 | repo 全体 再監査 + auto 修正（`1f51111`） | 6 次元 fan-out＋敵対的検証で確定 20 件。**auto 19 件を適用**（秘密漏れ 2 件＝Notion トークン prefix マスク・MCP 接続文字列の DB パスワード除去 / README・nvim-manual・keybinds・wezterm の実装乖離 / statusline 仕様に eff・reset・編集行数を同期 / 陳腐化 cheatsheet.pdf を git rm）。残 1 件は B5。旧 05-29 監査の 30 件リストは現状乖離のため superseded |
| 2026-06-18 | B5 `powershell/profile.ps1`（監査 doc-impl-02） | ユーザーが「作成」を選択。`powershell/profile.ps1` 正本を新設し `$PROFILE` から **dot-source**（管理者不要・W1 型の symlink 切れ回避）。新規 pwsh で `repo`/`v`/`vrepo`/`kanro`/`dotfiles` 動作確認。README/CLAUDE.md も実態へ更新 |

---

## 📘 仕様書・参照ポインタ（回収対象）

| ポインタ | 中身 |
|---|---|
| `docs/initial-prompt.md` | 原依頼・Phase 構成・意思決定背景（仕様の正本） |
| `memory/project_audit_2026_05_29.md` | 全体監査 35 件の一覧（B5 の供給源） |
| `docs/troubleshooting.md` | 既知地雷 #1〜（随時追記。上限番号は書かない＝陳腐化防止） |
| `docs/keybinds.md` / `docs/nvim-manual.md` | キー・操作仕様 |

---

## 運用ルール

- **新規の「残タスク」が出たら troubleshooting/memory に書くと同時にここへ 1 行追加**（散逸防止）。
- OPEN → CLOSED へ動かすときは**起点ファイルのステータスも更新**（二重台帳の乖離を防ぐ）。
- `hi` 起動時、Claude はこの OPEN 件数と上位項目を挨拶に含める。
