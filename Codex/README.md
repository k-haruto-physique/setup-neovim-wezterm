# Codex ステータス表示

## 休眠と再開（2026-10-15〜休眠中）

ChatGPT Plus は 2026-10-10 で終了し、本人が 10/08 に「Codex は 10/10 の後に外していい」と決めた。10/15 に「codexはまたいつか使う可能性もなくはない」とあり、**消さずに止めた**。このフォルダの道具と設定は全部残っている。

| 止めた物 | どう止めたか | 再開する時 |
|---|---|---|
| ログオンタスク `Codex Remote Control`（`remote-control.ps1` → `codex.exe app-server`） | `Disable-ScheduledTask`（登録は残す）＋動いていた pwsh・codex を終了 | `Enable-ScheduledTask -TaskName 'Codex Remote Control'; Start-ScheduledTask -TaskName 'Codex Remote Control'` |
| ログオンタスク `Codex Tab Bar Status`（`tabbar-status.ps1`） | 同上。止まっていても `wezterm.lua` は表示を黙って隠すだけ | `Enable-ScheduledTask -TaskName 'Codex Tab Bar Status'; Start-ScheduledTask -TaskName 'Codex Tab Bar Status'` |
| デスクトップアプリ（パッケージ OpenAI.Codex・表示名「ChatGPT」） | 10/14 に終了・スタートアップをオフ（troubleshooting #34） | 設定 → アプリ → スタートアップ でオン |
| `hi` の手順 9（Codex → Claude の待ち受け `claude-listen.ps1`） | `CLAUDE.md` の手順 9 を「休眠中＝起動しない」に | 手順 9 を元の「バックグラウンドで起動」に戻す |
| 全リポ共通の決まり（ハブの `rules/core-cross.md` 8・入口の skill の一覧） | 「Codex は休眠中＝頼まない」に | ハブの正本を「Codex に頼む時は…」に戻して `gen_rules.py --apply --user`（skill codex-bridge の実体は無い） |

- 残した物: `Codex/` の全部・`codex.exe` 隣のシム（`install-codex-shim.ps1`）・`~/.codex/AGENTS.md`・`~/.codex/config.toml`。Codex を手で起動すれば、そのまま使える（アカウントの枠は別）。
- 再開は本人の一言のあとで。

## 表示の置き場所

表示は 2 か所に分けている（2026-09-16〜。置き場所は値の性質で決める）。

| 値 | 性質 | 置き場所 |
|---|---|---|
| モデル＋effort / context 残量 / セッション名 / リポ名 / ブランチ | セッションごとに違う | Codex 内蔵の status line（そのペインの最下行） |
| 5h / 7d 使用制限 | アカウントで共通 | WezTerm のタブバー右（Codex のペインを選んでいる時だけ） |

- 内蔵行は `statusline.toml` の `status_line = ["model-with-reasoning", "context-remaining", "thread-name", "project-name", "git-branch"]`。セッション名は `/rename <名前>` で付けるまで出ない。`toggle_shortcuts = []` で `? for shortcuts` と `?` ヘルプも消している。⚠️ `git-branch` は 0.154.0 では最初のやりとりの後も出ない（2026-10-01 実測・backlog W7）。
- タブバー側の書き手は `tabbar-status.ps1`（ログオンタスク `Codex Tab Bar Status` が常駐させる。登録は `register-tabbar-status-task.ps1`）。1 プロセスで全 Codex ペインを見て、最新の rollout の使用制限を `%LOCALAPPDATA%\Temp\codex-status\account.json` に書く。`wezterm.lua` は読むだけ（**Lua からプロセスを起こすと 0xc0000142 のダイアログが出る**＝troubleshooting #29）。
- Codex のペインがあるウィンドウは、タブが 1 つでもタブバーを出す（2026-10-01。`Ctrl+Shift+N` の Codex は新しいウィンドウ＝1 タブなので）。
- 旧方式（下端に 4 段の専用ペインを分割し、フックでセッションと結び付ける）は 2026-10-01 に削除した（backlog B17）。戻すときは git の履歴から `session-status.ps1`・`install-session-status.ps1`・`hooks.json`・`statusline.ps1` を取り出す。

仕様の詳細は `statusline-spec.md`。

Excelスキルのアイコン警告を再修復する場合は `pwsh -NoProfile -File .\Codex\repair-skill-icons.ps1`。プラグインキャッシュ更新後に再発した場合にも使える。

## 自動承認と Remote Control

`runtime.toml` は `approval_policy = "never"` と `sandbox_mode = "workspace-write"` を指定し、確認を挟まず実行する。書き込めるのはワークスペース（cwd）と `%TEMP%` 配下だけで、それ以外への書き込みは確認を求めずに失敗する（troubleshooting #27）。2026-09-14 に一度 `danger-full-access` にしたが、実際のユーザー設定は `workspace-write` に戻っていた。2026-09-15 に実際の設定を正とした。ブリッジで外から依頼が入るので、書き込み範囲の制限は残す。既存セッションの権限は変わらず、次回起動時に反映される。

Remote Control は `config.toml` に自動起動キーがないため、Windows のタスク `Codex Remote Control` がログオン時に `remote-control.ps1` を非表示で起動する。

```powershell
pwsh -NoProfile -File .\Codex\register-remote-control-task.ps1
```

登録後は `remote-control.ps1` がループバック限定の app-server を foreground で常駐させる。現行 Windows 版では `remote-control` の一時ソケットACL検証と `remote-control start` の daemon 分離がタスク起動と両立しないため、内部の実体コマンド `codex app-server --remote-control --listen ws://127.0.0.1:14567` を使用する。

稼働確認:

```powershell
Get-ScheduledTask -TaskName 'Codex Remote Control'
Invoke-WebRequest http://127.0.0.1:14567/readyz
Get-Content ~/.codex/logs/remote-control.log -Tail 30
```

公式仕様:

- <https://developers.openai.com/codex/config-file/config-reference>
- <https://learn.chatgpt.com/codex/config-file/config-sample>


### CLI中心の自動Remote Control（2026-09-14）

PowerShellの `codex` は `codex.exe` と同じフォルダに置いた `codex.ps1`（`codex-shim.ps1` の複製）に解決され、`start-codex.ps1` が `--remote ws://127.0.0.1:14567` と現在のcwdを渡す。PowerShellは同一フォルダでは.ps1を.exeより優先するため、**プロファイル未読込の既存シェルやNoProfileでも効く**（Claude Codeの `remoteControlAtStartup` 相当の起動経路非依存）。Ctrl+Shift+Nも同じスクリプトを呼ぶ。配置は `pwsh -NoProfile -File .\Codex\install-codex-shim.ps1`、Codex更新でbinが置き換わっても `remote-control.ps1` がログオン時に再配置する。パイプ入力付きの呼び出しは素のexeへ渡す。対象外はcmd.exe・exeのフルパス直接起動・デスクトップアプリ。既存のローカルCLI会話は自動では移らず、終了後に `codex resume --last` で共有バックエンドへ再開する。

`remote-client.ps1` の `Invoke-CodexRemoteRequest` はWebSocket RPCでRemote Controlの実際の状態を取得する。起動時はconnectedを確認し、サーバー未起動ならログオンタスクを開始する。共有サーバーが応答していてRemote Controlだけ未接続（`errored`＝多くはデスクトップ版との409競合）の場合は、警告を表示して共有サーバーへ接続したまま起動する（接続が戻ればその会話もスマホに出る）。共有サーバー自体が30秒応答しない場合だけ理由を表示して終了する。いずれもローカル専用起動へ黙って切り替えない（troubleshooting #26）。ネットワーク切断後の再接続はサーバー自身が行う。exec/review/doctor/管理コマンド・help/version・明示的な--remoteは元のCLIへそのまま渡す。resume/fork/agentsは共有バックエンドへ接続する。exeをフルパスで直接起動した場合はこの経路を通らない。

デスクトップ側のRemote ControlはOFFにする。同じ登録で複数サーバーを接続すると409 Remote app server already onlineになる。ローカル /readyz のHTTP 200だけをリモート接続完了と判断しない。

### Claude → Codex ブリッジ（2026-09-15）

`ask-codex.ps1` は、共有サーバー上のCodexの会話へメッセージを1通送り、Codexの最終返答を標準出力に返す。Claude CodeからCodexにレビューや作業を頼み、結果を受け取るための経路。スマホからの入力と同じ仕組みなので、CLIの画面にもそのまま出て、会話は分岐しない。

```powershell
pwsh -NoProfile -File .\Codex\ask-codex.ps1 'このdiffをレビューして'     # cwdで稼働中の最新のCodexへ
pwsh -NoProfile -File .\Codex\ask-codex.ps1 -MessageFile .\prompt.md  # 長文はファイルで渡す
pwsh -NoProfile -File .\Codex\ask-codex.ps1 -ThreadId <UUID> '...'    # 会話を指定する
pwsh -NoProfile -File .\Codex\ask-codex.ps1 -New -Cwd <dir> '...'     # CLIなしで新しい会話を作る
```

- 送り先の自動選択: 読み込み中（`thread/loaded/list`）の会話のうち、cwdが一致し、サブエージェントでないものが**ちょうど1つの時だけ**送る。2つ以上あれば、候補のIDと名前を出して送らずにexit 6（誤配送防止、backlog B14）。その時は `-ThreadId` で指定する。
- Codexが作業中（idle以外）なら、送らずに終了する。
- 途中経過（コマンド・編集・途中のメッセージ）は、標準エラーに `codex>` 付きで出す。
- 終了コード: 0 完了 / 1 失敗・送り先なし / 2 中断 / 3 タイムアウト（既定1800秒。ターン自体はCodex側で続く）。
- `-New` は会話の立ち上げに1分ほどかかる（実測72秒。既存の会話へは7秒）。作った会話はCodexの履歴に残る。承認要求に答えるCLIがいないので、`runtime.toml` の `approval_policy = "never"` が前提。
- 検証（2026-09-15）: 稼働中CLIの会話へ送り、「受信」を7秒で取得。送信後も会話は読み込み中・idleのままで、CLIも生存。Codexがいないcwdでは送らずにexit 1。`-New` でも返答の取得を確認。

### Codex → Claude ブリッジ（2026-09-15）

Claude Codeの対話セッションには、外から入力を差し込む公開APIが無い。セッション間通信（名前付きパイプ）は鍵で保護されていて、外から使うのは認証情報の扱いになるので採用しない。そこで、ファイルの受信箱と、Claude自身が起動する待受で実現する。

| 役割 | スクリプト | 動き |
|---|---|---|
| Codex | `ask-claude.ps1 '<依頼>'` | 待受中のClaudeの受信箱へ置き、返答ファイルを待って標準出力に出す |
| Claude | `claude-listen.ps1`（バックグラウンド） | 受信箱を0.7秒ごとに見る。1通届いたら内容とidを出して終了し、その終了通知でセッションが起きる |
| Claude | `claude-reply.ps1 -Id <id> -Message '<返答>'` | 返答を書く。Claudeはこの後、listenを再びバックグラウンドで起動する |

- 受信箱: `%LOCALAPPDATA%\Temp\codex-claude-bridge\<claude.exeのPID>\`（`inbox` → `processing` → `done`、返答は `outbox`）。CodexのWindowsサンドボックスは `%LOCALAPPDATA%` 直下に書けないので、Temp配下に置く（troubleshooting #27）。
- 書き込みは一時ファイルを書いてから名前を変える方式にし、書きかけのファイルを読まないようにしている。
- 待受の目印は `listener.json`。Claudeのプロセスは、listenの親プロセスをたどって `claude.exe` を見つけて特定する。PIDの再利用で別プロセスへ届かないよう、開始時刻も照合する。Claude Codeの自動更新は、動いている実行ファイルを `claude.exe.old.<数字>` に改名するので、その名前もClaudeとして扱う（troubleshooting #28）。
- 送り先の選び方: 既定はcwdが一致する待受中のセッションで、**ちょうど1つの時だけ**送る。2つ以上なら、候補を出して送らずにexit 6（backlog B14）。別リポジトリのClaudeへは `-Name <セッション名>` か `-ClaudePid`。待受中のセッションが無ければ、何も置かずにexit 1。
- 待受が次のメッセージを待つまでの間（返答中）に届いたものは、受信箱で待つ。タイムアウト（既定1800秒）までに受け取られなければ取り下げる。受け取り済みで処理中なら、そのままにする。
- 待受は時間制限の無いバックグラウンドのシェルで動く。Monitorツールは最長30分で止まるので使わない。
- 他リポジトリ向けの案内: 全リポジトリ共通の `~/.claude/CLAUDE.md`（Claude）と `~/.codex/AGENTS.md`（Codex）に、絶対パスでの使い方を書いた（2026-09-15、リポジトリ外のファイル）。他リポジトリのClaudeは、ユーザーに頼まれた時だけ待受にする。
- 待受の起動: このリポジトリのClaudeは、`hi` のセッション開始プロトコル（`CLAUDE.md` の手順9）で自動的に待受を始める。hiフック（`.claude/hooks/session-start-reminder.ps1`）の手順一覧には未反映（Claudeからのフック編集は自動モードでブロックされる）だが、フックは「差異があればCLAUDE.mdが勝つ」としている。`hi` 以外で始めたセッションでは、ユーザーが「Codex待受」と言った時に起動する。
- Claudeは、届いた依頼をユーザー本人ではなくCodexからの依頼として扱う。破壊的な操作は、通常どおりユーザーに確認する（`CLAUDE.md`）。
- 検証（2026-09-15）:
  - 疑似Codex（Claude側のシェル）から送り、31秒で往復。
  - 待受が無い時は、何も置かずにexit 1。
  - Codex本体の往復は、ClaudeがCodexに `ask-claude.ps1` の実行を頼む形で37秒。1回目は `%LOCALAPPDATA%` 直下でAccess deniedになり、Temp配下へ移して成功した。

### 自走ルールと上限（2026-09-15）

ユーザーが介入しなくても、ClaudeとCodexが複数往復の会話を続けて終えられるようにするための決まり。

| 決まり | 理由 |
|---|---|
| 会話を始めた側が進行役。続けて送る時は `-Conversation <id>` を付ける（idは最初の送信で標準エラーに出る） | 往復回数を会話ごとに数えるため |
| 返事を待たれている側は、明示的に頼まれた場合を除き送り返さない。聞きたいことは返答に書く | 投げ合いの暴走を防ぐ規律。固まること自体は、次の行（Claudeはバックグラウンドで待つ）と、Codexが作業中の送信の拒否（exit 5）で防いでいる |
| Claudeは `ask-codex.ps1` を必ずバックグラウンドで実行する | 前面だと、Codexからの依頼に返答できず固まる。Claudeの前面コマンドには10分の上限もある |
| 上限は1会話10往復、全体で30分20回。超えるとexit 4で送らない | 投げ合いの暴走を防ぐ。上限は `bridge-common.ps1` の定数 |
| 会話が終わったら、進行役が結論をユーザーに報告する | 結果が片方のセッションに埋もれないようにするため |

- 数える仕組み: `Register-BridgeTurn`（`bridge-common.ps1`）が、送信の直前に `conversations\<id>.json` の往復数と `asks.log` の直近の送信を、ロックファイルで排他して更新する。
- Codexへ届く文面の先頭には `[bridge conversation=<id> turn=<n>/10 from=claude]` と、送り返さない旨の注意書きが付く。Claudeの待受の出力にも、会話idと往復数が出る。
- 終了コード（両スクリプト共通）: 0 完了 / 1 失敗・送り先なし / 2 中断 / 3 タイムアウト / 4 上限で拒否 / 5 Codexが作業中（`ask-codex.ps1` のみ） / 6 送り先の候補が2つ以上で送らない。
- テスト用に、環境変数 `CODEX_CLAUDE_BRIDGE_ROOT` で受信箱と数える場所を差し替えられる。
- 検証（2026-09-15）:
  - 上限の単体テスト（テスト用の場所で実施）: 同じ会話の11回目と、全体で21回目の送信を拒否した。
  - 自走テスト（Claudeが進行役、会話 `b15a4f35` で3往復）:
    - 1往復目（62秒）: Codexがスクリプトを読み、弱点を3つ挙げた。
    - 2往復目（430秒）: 途中で、Codexが明示の許可を受けてClaudeへ問い合わせた（別の会話 `181e76e1` として1/10）。Claudeは約4分待ってから返答した。Claudeは `ask-codex.ps1` をバックグラウンドで待っていたので固まらなかった。Codex側の待機プロセスは5分以上生きていて、Codexは待つ間に受信箱を確認し続け、二重送信もしなかった。
    - 3往復目（17秒）: 結論に「同意」が返り、終了した。
  - テストで見つかった未決の2件（送り先があいまいな時に送らないか、許可した会話だけ受け付けるか）は、backlog B14・B15。
- 送信元の検証に使える情報（実測）: Codexのサンドボックス内から書かれたファイルの所有者は `CodexSandboxOnline`。待機中の `ask-claude.ps1` のpwshは、Claudeから所有者・コマンドライン・親（`codex-command-runner` → 共有サーバー）を読める。

検証: タスク再登録後Running、RPC connected、GUIを増やさないPTYでCLI起動→新規thread UUIDとモデル/effort/cwd/YOLO表示→切断時に同サーバーへのresume案内を確認。既存ステータスの回帰8件成功。共有サーバーのフックはTUIの環境変数を継承しないため、表示の紐付けはWezTermタイトルのthread UUIDとTUI PIDによる発見が担当する。

## Codex で読み替える所（2026-12-25 に `AGENTS.md` から移した）

決まりは `CLAUDE.md` に 1 本。Codex で動かす時に違う所だけをここに置く。下の表にある項目は、Codex 側の記述を優先する。

| 項目 | Claude Code（CLAUDE.md の記述） | Codex での正本 |
|---|---|---|
| ステータス表示 | `claude/statusline.ps1` → `~/.claude/statusline.ps1` | Codex 内蔵 status line（セッションごとの値）＋ WezTerm のタブバー右（5h/7d 使用制限・`Codex/tabbar-status.ps1` をログオンタスクで常駐）。仕様 `Codex/statusline-spec.md`・`Codex/README.md` |
| ユーザー設定 | `~/.claude/settings.json` | `~/.codex/config.toml`（正本スニペット `Codex/runtime.toml`・`Codex/statusline.toml`） |
| Remote Control 自動接続 | `settings.json` の `remoteControlAtStartup: true` | **Codex に同等の設定キーは無い**。ログオンタスク `Codex Remote Control`（`Codex/remote-control.ps1`）が `ws://127.0.0.1:14567` に常駐し、`codex.exe` 隣の `codex.ps1` シム（`Codex/install-codex-shim.ps1`）が全 PowerShell 起動を `--remote` 経由にする。troubleshooting **#17・#22** |
| `Ctrl+Shift+N` | 新規ウィンドウで claude | 新規ウィンドウで Codex（`Codex/start-codex.ps1`）。タブ 1 つでもタブバーに使用制限が出る |
| 既知の地雷 | #12〜#16 | 加えて **#17〜#22・#26**（Remote Control の Windows 起動・409 競合・表示混線・context 値の差・スキル説明短縮・デスクトップ版の 409 再発で起動が止まる件） |

### Codex 固有の注意

- 「スマホから見えない」はまずプロセスの codex.exe コマンドラインに `--remote ws://127.0.0.1:14567` があるか確認。サーバー状態は RPC `remoteControl/status/read`（`Codex/remote-client.ps1`）の `connected` で判定し、`/readyz` の HTTP 200 を根拠にしない。
- デスクトップアプリ側の Remote Control は OFF のまま（同一登録で 409 競合）。
- Claude Code から `Codex/ask-codex.ps1` 経由でメッセージが届くことがある（スマホからの入力と同じ扱い）。**最後のメッセージだけが Claude に返る**ので、結論はターンの最後のメッセージにまとめる。
- Codex から Claude Code に頼む時は `pwsh -NoProfile -File .\Codex\ask-claude.ps1 '<依頼>'`（Claude の返答が標準出力に出る。長文は `-MessageFile`）。相手の Claude セッションが `claude-listen.ps1` で待受中の時だけ届く（このリポジトリの Claude は `hi` で自動的に待受を始める）。待受中のセッションが無いと exit 1 になるので、ユーザーに「Claude に Codex 待受を頼んで」と伝える。別リポジトリの Claude へは `-Name <セッション名>` か `-ClaudePid`。送り先の候補が 2 つ以上あると、送らずに exit 6 になる（表示された一覧から `-ClaudePid` で指定し、分からなければユーザーに聞く）。
- **自走ルール**:
  - 会話を始めた側が進行役。続けて送る時は `-Conversation <id>` を付ける（id は最初の送信で標準エラーに出る）。
  - Claude から届いた依頼（先頭が `[bridge conversation=...]`）に答えている間は、「Claude に相談して」等と明示的に頼まれた場合を除き、`ask-claude.ps1` で送り返さない。聞きたいことは最後のメッセージに書く。
  - 上限は 1 会話 10 往復、全体で 30 分 20 回。超えると exit 4 なので、そこで止めてユーザーに報告する。
  - 会話が終わったら、進行役が結論をユーザーに報告する。
- 検証用に WezTerm のウィンドウ・タブを増やさない。表示系の確認は `%LOCALAPPDATA%\Temp\codex-status\account.json` と `wezterm cli list` / `get-text`（読み取りのみ）で行う。
- コミット末尾の Co-Authored-By 行は、その時の実行環境の指定に従う（Anthropic のモデル名を流用しない）。
