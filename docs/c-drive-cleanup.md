# C: の掃除（2026-11-11）と、変えた設定の戻し方

C: の空きが 8.9GB まで減ったので掃除した（本人「ストレージ容量不足が深刻」「作業ログとかキャッシュほぼいらんよなガッツリ削除しよう」）。空きは 8.9GB → 約 292GB（ページファイルの分は再起動のあとに増える）。

## 何が C: を食っていたか（掃除の前）

| 物 | 量 | どうしたか |
|---|---|---|
| ゲーム（Steam） | 約 160GB | 遊んでいない物を消した（本人の OK） |
| 動画の作業フォルダ・作業中の素材の写し | 約 120GB | 古い版（`v1`〜 の最新以外）だけ消した。撮影の元の動画の多くは、もう外付けの SSD にしか無い（C: の `Videos\<日付>_…` は SSD へのジャンクション）。C: に実物があるのは作業中の物だけ＝残した |
| `%LOCALAPPDATA%\Temp\claude` | 54GB | **Claude Code の裏の作業のログ（`tasks\*.output`）が 1 本 5GB まで膨らむ**。終わったセッションのフォルダと、24 時間書かれていない `.output` を消した |
| ページファイル | 30GB | 自動から 8〜16GB に固定（12/24 に上限だけ 32GB へ上げた・下） |
| `~/.claude/projects` の会話の記録 | 20GB | 14 日より前の `.jsonl` を消した（memory は残す） |
| NVIDIA app の更新の一時物 | 13GB | `ota-artifacts\*\post-processing` を消した |
| 休止状態のファイル | 6.3GB | 休止状態を切った（下） |
| npm・pip のキャッシュ、アプリのログ | 約 9GB | 消した |

ほかのリポの作業の物（リポの中の古い版）は、それぞれのリポの受信箱に頼んだ（ここでは触らない）。

## 変えた設定と戻し方（管理者の PowerShell）

| 設定 | 今 | 戻す |
|---|---|---|
| 休止状態（高速スタートアップも止まる） | 切った（`powercfg /h off`） | `powercfg /h on` |
| ページファイル | C: に 8192〜32768MB（始めは 8GB・要る分だけ自動で広がる）。11/11 は上限 16384 だった。メモリが足りず、本人が 12/24 に上限を 32768 へ上げた。上限まで広がると C: の空きを使う（12/25 14 時は 17.8GB まで広がっていて、あと約 15GB） | 11/11 の形へ: `Get-CimInstance Win32_PageFileSetting \| Set-CimInstance -Property @{InitialSize=8192;MaximumSize=16384}` → 再起動。自動に戻す: `Set-CimInstance -InputObject (Get-CimInstance Win32_ComputerSystem) -Property @{AutomaticManagedPagefile=$true}` → 再起動 |
| 復元ポイントの置き場 | 上限 10GB（`vssadmin resize shadowstorage /for=C: /on=C: /maxsize=10GB`） | 上限を外す: `vssadmin resize shadowstorage /for=C: /on=C: /maxsize=UNBOUNDED`（または 5% などに） |

メモリが足りずに「仮想メモリが不足」と出るようになったら、まずページファイルの上限（今は 32768）と C: の空きを見る。Windows の「空き」（`Win32_OperatingSystem` の `FreeVirtualMemory`）は今の大きさの分だけで、これから広がる分を含まない＝本当の残りは「空き＋（上限−今の大きさ）」。

## 消したアプリと入れ直し方（2026-11-24・本人「いらないのではないか」）

使った跡が無いので消した（合わせて約 12GB）。要る時は入れ直す。

| アプリ | 消した理由 | 入れ直す |
|---|---|---|
| Docker Desktop | データのディスクの最後の書き込みが 4 月。仕事の DB は本番で Docker を使わない決まり＝開発用の compose が残っているだけ | `winget install Docker.DockerDesktop`（WSL も入る） |
| WSL | 中身は Docker 用の `docker-desktop` だけだった | `wsl --install`（Docker を入れ直せば一緒に入る） |
| Notion（アプリ） | 最後に開いたのが 5 月。Claude の Notion MCP はアプリと関係なく node で動く＝そのまま使える | Microsoft Store の Notion か `winget install Notion.Notion` |
| GitHub Desktop | 最後が 9 月。普段は `gh`（GitHub CLI）＝こちらは残した | `winget install GitHub.GitHubDesktop` |

Notion は本体のアンインストールのあと、空のフォルダと起動時の登録（`HKCU\...\Run` の `electron.app.Notion`）が残っていたので手で外した。WSL は「アプリと機能」に名前が残り再起動待ちだった＝再起動で消える見込み。Notion Calendar も本人の OK で外した（本体はもう無く、空のフォルダ・起動時の登録 `com.cron.electron`・`%APPDATA%\Notion Calendar` だけ残っていた）。要る時は Microsoft Store か公式サイトから入れ直す。

同じ日に、使った跡の無い 7 つも本人の OK で消した（合わせて約 1.5GB・入れ直しはどれも `winget install <ID>`）。

| アプリ | 最後に使った跡 | winget の ID |
|---|---|---|
| MuseHub | 2025/9 | `Muse.MuseHub` |
| PS Remote Play | 跡なし | `PlayStation.PSRemotePlay` |
| iCloud Outlook（iCloud 本体は残した） | 跡なし | iCloud を入れ直すと付いてくる |
| SanDisk Memory Zone | 2/15 に 1 回開いただけ | `SanDisk.MemoryZone`（USB メモリを使うのに要らない＝ドライバーではなくファイル整理とバックアップのおまけ。SanDisk の暗号化の金庫は USB メモリの中に入っていて別物） |
| DBeaver | 4/2（DB は pgAdmin で見る） | `DBeaver.DBeaver.Community` |
| Canva（PC 版・ブラウザ版で足りる） | 4/2 | Microsoft Store の `XP8K17RNMM8MTN` |
| Audacity | 2025/10 | Microsoft Store の `XP8K0J757HHRDW` |

設定の残り（`%APPDATA%` の SanDisk・DBeaverData・audacity）も外した。`C:\Program Files\Audacity` の空のフォルダだけ管理者でないと消せず残っている（害なし）。

次に消してよい候補（本人「いずれは全部けしてもいい」）＝ゲームのランチャー（Steam・Epic Games・Epic Online Services・GOG Galaxy＝ゲームは 1 本も入っていない・起動時に立ち上がる）、Tableau（最後 8/13）、QGIS 3.44（仕事のリポで使う＝そちらに聞いてから）。

`!`（bash）から pwsh のスクリプトを流すと、`Write-Host` の日本語が化ける（Shift_JIS で出た物を UTF-8 として読むため。BOM を付けても直らない・動きは正しい）。スクリプトの頭に `[Console]::OutputEncoding = [Text.Encoding]::UTF8` を書く。

## 次にまた C: が減ったら（見る順）

0. `python claude/clean_c_drive.py` で一覧を見る → よければ本人が `--go` を付けて流す。2026-12-25 の時点で大きかったのは、動いている会話の一時フォルダ（`%LOCALAPPDATA%\Temp\claude\s\<番号>`・合計 59.7GB・動画のコマや PDF）＝持ち主の会話に片づけを頼む。

1. `%LOCALAPPDATA%\Temp\claude` … 動いているセッションの ID（`~/.claude/sessions/*.json` の `sessionId`）に無いフォルダと、24 時間書かれていない `tasks\*.output` は消してよい。**動いているセッションのフォルダの丸ごとは消さない**（作業の途中の物がある）。
2. 動画の作業フォルダの `v1`〜 … 最新の `v` 以外。
3. `~/.claude/projects` の古い `.jsonl`（resume できなくなるだけ・memory は別）。
4. npm・pip・uv のキャッシュ（`npm cache clean --force`・`python -m pip cache purge`・`uv cache clean`。uv は MCP サーバーが動いていると鍵を持っていて消せない）。
5. 管理者: `Dism /Online /Cleanup-Image /StartComponentCleanup`、`C:\Windows\SoftwareDistribution\Download`。

🔴 **重なり探しはジャンクションを飛ばす**: Python の `os.walk` や `Get-ChildItem -Recurse` はジャンクションの先までたどる。C: の `Videos\<日付>_…` は SSD へのジャンクションなので、たどると「C: と SSD に同じ物がある」と見えて、それを消すと **SSD の原本を消す**（2026-11-11 に一覧がこれを含み、流す前に気づいて止めた）。大きさを測る・重なりを探す時は reparse point を飛ばし、消すのは本物のフォルダだけにする。素材を C: から外すのは YouTube 側の決まった道具（MD5 で照合 → 消す → ジャンクションに張り直す）に任せる。

Claude Code の自動の許可（auto mode）は、戻せない削除とほかのセッションを止めるのを止める。消す物はスクリプトに書き出し、本人が `!` で流す（管理者の物は `! pwsh -NoProfile -Command "Start-Process pwsh -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-NoExit','-File','<スクリプト>'"`。`!` は bash で動くので pwsh で包む）。
