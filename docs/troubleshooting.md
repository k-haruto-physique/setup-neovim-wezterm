# トラブル対応記録

このリポジトリのセットアップで実際に遭遇した問題と解決策を残す。
**新規問題に当たったら必ず追記**（凡庸な選択を避けるための一次資料）。

---

## 1. 🔥 日本語 IME × Vim 風キーバインドが**動かない**

### 症状

- WezTerm のコピーモードで `h` `j` `k` `l` を押してもカーソル移動しない
- Neovim の Normal モードで hjkl やコマンドが効かない
- Esc を押しても Insert モードから抜けられない

### 原因

**Windows の IMM/TSF レイヤが、ASCII 文字キーを WezTerm/Neovim より先に奪っている**。

`config.use_ime = true`（WezTerm 設定）の場合、各アプリは IME を経由してキー入力を受け取る。IME が ON だと:

| キー | IME ON の挙動 |
|---|---|
| `h` `j` `k` `l` 等の文字 | IME がローマ字変換待ち状態にして握る → WezTerm/Neovim に届かない |
| 矢印キー `←↓↑→` | IME はスルー → 正常に届く |
| `Esc` | IME OFF は動作するが、その入力イベント自体が消費されることがあり Normal モード遷移しないことがある |
| `Ctrl+Shift+X` 等の修飾キー組合せ | IME はスルー → 正常に届く |

### 対策（優先順）

1. **コピーモード/Normal モードに入る前に必ず IME OFF**（`半角/全角` or `Alt+~`）
2. 矢印キーを使う（IME 影響なし）
3. **Neovim 側**: `:Tutor` で Esc 問題に当たったら `Ctrl+[` を Esc 代替として使う
4. 将来的に: 入口バインドで IME を強制 OFF する仕組み（Phase 4 検討事項）

### ステータス

- 2026-05-22: 矢印キーを WezTerm copy_mode に追加（hjkl と併設）

---

## 2. WezTerm 設定 reload しても古いハンドラが残る

### 症状

- `wezterm.lua` を編集して reload しても、過去の `wezterm.on("update-status", ...)` 等が画面に残骸を吐く
- `set_right_status` で旧 addon の文字列（`cwd=... branch=... ctx_remaining=...`）が出る

### 原因

`config.automatically_reload_config = true` は **config 値は再評価する**が、**`wezterm.on(...)` で登録した過去のイベントハンドラは解除しない**。
プロセスが生きてる限り、過去に登録した関数はメモリ上に残り続け、毎回 fire する。

### 対策

**WezTerm プロセスを完全に終了して再起動**（reload では不可）。
- 全タブ・ウィンドウを閉じる
- `Get-Process wezterm-gui` で残プロセス確認、必要に応じて `Stop-Process -Force`
- 新規 WezTerm 起動

### ステータス

- 2026-05-22: 確認・対処済み。`wezterm.lua` 内のコメントとしても明記。
- **2026-05-22 追記**: 透過率動的切替を試行錯誤する過程で同一セッション中に config reload を 30 回以上行った結果、過去の `update-status` ハンドラが蓄積し、`window_background_opacity` を md ペインだけで意図と逆の値（0.85）に書き換える現象が発生。**静的 `config.window_background_opacity = 0.95` 統一に方針変更後も、WezTerm を完全再起動するまで残骸ハンドラが上書きし続けた**。長時間のチューニングセッション後は WezTerm 再起動が必須。
- **2026-05-27 追記（精度向上）**: 一時的に入れたコピーモード時の緑背景 override（`update-status` の `overrides.colors.background`）を、ファイルを元に戻したあと **`Ctrl+Shift+R` のリロードだけで消せた**。区別: ハンドラが出す **config 値の上書き**（colors / opacity 等）は、最新クリーン版ハンドラが reload 後に最後に fire して上書きすれば reload で復帰できることがある。完全再起動が必須なのは、ハンドラの **重複登録そのものによる副作用**（残骸の文字列描画・競合による意図と逆の値書き換え）を断つ場合。「値の上書き合戦は最新版が勝てる／ハンドラの数は reload では減らせない」と覚える。

---

## 3. コピーモード突入時に「画面下に謎のプロンプト」

### 症状

WezTerm の CopyMode に入った瞬間、ペイン下部に見覚えのない「プロンプトらしき表示」が出る。
たとえば:

```
❯  
─────────────────────────────────────────
  ◆ Opus 4.7 (1M context) │ ◈ ctx:19%/1M
  ▸ ~/Documents/...
```

### 原因

**Claude Code の TUI statusline**（=Claude Code が自分の画面下部に常時描いている情報帯）。
WezTerm が画面を**凍結**し、カーソルが下方向に navigable になるため、普段視界の隅で流れていたものが初めて目に止まる。

### 対策

不要。Claude Code の正常動作。コピーモードの仕様。

### ステータス

- 2026-05-22: 切り分け完了。`wezterm cli get-text` で各ペイン下部を吸い出して確認した。

---

## 4. nvim が winget と scoop で 2 系統並存

### 症状

`where.exe nvim` が 2 つのパスを返す:
- `C:\Program Files\Neovim\bin\nvim.exe` (winget)
- `C:\Users\81809\scoop\shims\nvim.exe` (scoop)

PATH 順で勝者が決まるが、片方が自動更新で先行すると silent にバージョンが切り替わる。Claude Code の npm 版残骸問題と**同型のリスク**。

### 対策

`scoop uninstall neovim` で物理削除し、`winget` に一本化（`initial-prompt.md` の意思決定に整合）。

### ステータス

- 2026-05-22: 完了。winget 0.12.2 単独構成。

---

## 6. Markdown のヘッダー/コードブロックに背景塗りが残る

### 症状

`lang.markdown` Extras 有効化後、`render-markdown.nvim` を `enabled = false` にしても、見出し行・コードブロック・引用ブロックの**背景色塗り**が消えない。Treesitter の文字色付けは効いているのにベタ塗り背景だけが残る。

### 原因

**2 つの罠が重なっていた**:

1. **`render-markdown.nvim` のさらに下層に、Treesitter の `@markup.*` ハイライトグループ自体に背景色が設定されている**。tokyonight などの colorscheme が下記グループに `bg` を入れているため、render-markdown を無効化しても下の層が残る:
   - `@markup.heading.1.markdown` 〜 `@markup.heading.6.markdown`
   - `@markup.raw.block.markdown`（コードフェンス）
   - `@markup.quote.markdown`
   - 旧 syntax 互換の `markdownH1`〜`markdownCodeBlock` も同様

2. **`ColorScheme` autocmd だけでは取り逃す**。LazyVim は起動時に colorscheme をロード → `ColorScheme` イベント発火、そのあとにプラグイン spec の `init` が走るため、**autocmd が登録される時点で ColorScheme は既に発火し終わっている**。よって登録した autocmd が一度も呼ばれず、bg=NONE 上書きが効かない。

### 対策

`init` で 3 イベントに同じ callback を登録する:

```lua
vim.api.nvim_create_autocmd("ColorScheme",   { pattern = "*",  callback = strip })
vim.api.nvim_create_autocmd("VimEnter",      { callback = strip })  -- 起動直後の決定打
vim.api.nvim_create_autocmd("FileType",      { pattern = { "markdown" }, callback = strip })
```

`VimEnter` が決定打で、起動直後の colorscheme ロード済状態で必ず実行される。`FileType markdown` は実際に md を開いた時の念押し。

### ステータス

- 2026-05-22: `nvim/lua/plugins/markdown.lua` で対処完了。`render-markdown.nvim` 自体は `enabled = false` のまま、Treesitter のグループ bg だけを上書き除去している。

---

## 5. 既存 `%LOCALAPPDATA%\nvim` が LazyVim ではなく手書き lazy.nvim 設定だった

### 症状

LazyVim スターターを入れる前提だったが、既に手書き lazy.nvim 設定が存在し（init.lua、lua/config、lua/plugins フル装備）、内容も非自明（gruvbox-material、LSP 手書き、neo-tree、Telescope 等）。

### 対策

2 重保全:
- ファイルシステム: `%LOCALAPPDATA%\nvim` → `%LOCALAPPDATA%\nvim-backup-2026-05-22`
- リポジトリ: `setup-neovim-wezterm\docs\legacy-nvim\` にコピー（Git 追跡で永久保存）

`%LOCALAPPDATA%\nvim-data` も同様に `-backup-2026-05-22` にリネーム。

### ステータス

- 2026-05-22: 完了。次フェーズで LazyVim スターターをクリーン導入予定。

---

## 7. nvim 起動時 `Unmet requirements for nvim-treesitter: C compiler ❌`

### 症状

LazyVim 起動直後（`VeryLazy` autocmd）に赤字エラー:

```
Error in User Autocommands for "VeryLazy":
Unmet requirements for nvim-treesitter `main`:
- ❌ `C compiler`
- ✅ `curl`
- ✅ `tar`
- ✅ `tree-sitter (CLI)`
Press ENTER or type command to continue
```

`curl` / `tar` / `tree-sitter` は揃っているが **C コンパイラだけ欠落**。

### 原因

`nvim-treesitter`（`main` ブランチ）は各言語パーサを**実行環境でCソースからその場コンパイル**する設計。Windows 11 素の状態には gcc/clang が無いため要件未達。放置するとパーサ生成に失敗し、シンタックスハイライト・インデントが効かない。

### 対策

エラーメッセージ自身が案内する winget コマンドで **WinLibs (MinGW-w64 / gcc)** を導入:

```powershell
winget install --id=BrechtSanders.WinLibs.POSIX.UCRT -e
```

導入後の確認（**PATH 関連の教訓どおり新規ターミナルで実体確認**）:

| 確認項目 | コマンド | 期待値 |
|---|---|---|
| 実体パス | `where.exe gcc` | `...\WinLibs.POSIX.UCRT_..._8wekyb3d8bbwe\mingw64\bin\gcc.exe` |
| バージョン | `gcc --version` | `gcc.exe (MinGW-W64 x86_64-ucrt-posix-seh ...) 16.1.0` |
| nvim 側 | `:checkhealth nvim-treesitter` | `C compiler` が ✅ |

User PATH に追加された bin（新規シェルで有効・既存シェルは要再起動）:
`C:\Users\81809\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin`

### ステータス

- 2026-05-26: WinLibs gcc **16.1.0**（UCRT / POSIX threads）を winget で導入完了。インストール直後の既存シェルでは PATH 未反映のため、実体パス直叩きで `gcc --version` 動作を確認済。**WezTerm / Neovim を再起動**すれば PATH 反映され、`:checkhealth nvim-treesitter` で C compiler ✅ になる見込み。
- **2026-06-18: 解決確認（CLOSE）**。`where.exe gcc` → WinLibs 16.1.0、nvim headless で `vim.fn.executable('gcc')=1`、さらに **treesitter パーサが 27 個コンパイル済**（bash/c/lua/sql/python/markdown 等）。パーサ生成は gcc 成功が前提なので C compiler は実働確定。backlog B4 CLOSED。

---

## 8. SQL に LSP が無い（補完・定義ジャンプ不可） → postgres_lsp 導入

### 症状

`.sql` を開いても `K`（hover）も `g d`（定義ジャンプ）も補完も効かない。整形（`:w` で sqlfluff）と Treesitter 色分けは効く。

### 原因

LazyVim の `lang.sql` Extras は **整形/lint (sqlfluff) しか入れず、LSP サーバを入れない**。Mason 実体を直接確認したところ SQL 系 LSP のバイナリが一つも無かった（2026-05-26 調査）。設定漏れではなく Extras の仕様。

### 対策（採用: postgres_lsp）

候補比較の結論:

| 候補 | 判定 | 理由 |
|---|---|---|
| `sqls` | ✗ | GitHub **archived**・Mason から消えた・lspconfig 非推奨 |
| `sqlls`（sql-language-server） | △ | 汎用。PG 固有構文に弱く、補完に DB 接続必須 |
| **`postgres_lsp`（postgres-language-server）** | ◎ **採用** | PostgreSQL 特化。本物の PG パーサ (libpg_query) で PostGIS も正しく解釈。**DB 未接続でも**構文診断・型チェック・関数補完・hover が動く。Supabase が活発にメンテ |

設定: `nvim/lua/plugins/sql-lsp.lua`（lspconfig 登録 + Mason ensure_installed）。

### 導入時の地雷（重要・mason registry v0.25.0 / lspconfig 実定義で確認済）

1. **名前を間違えると Mason が起動時にエラーを出す**（初回これで踏んだ）。正しい名前:
   - Mason パッケージ名 = **`postgres-language-server`**（×`postgrestools`。旧称につられると `ensure_installed` で「パッケージ無し」エラー）
   - 実体バイナリ = `postgres-language-server`
   - lspconfig サーバ名 = `postgres_lsp`
   - `:MasonInstall postgres-language-server` で入れる。
2. **lspconfig 既定 cmd は `{ "postgres-language-server", "lsp-proxy" }`** で正しい → `sql-lsp.lua` で cmd を上書きしない（最初 `postgrestools` で上書きしていたのが誤り）。
3. mason-lspconfig 連携は使わず `mason = false` + mason.nvim の `ensure_installed` に一本化（決定的に・名前の取り違え防止）。registry には `neovim.lspconfig: postgres_lsp` マッピングが存在する。
4. **起動条件が厳しい（最重要）**: lspconfig 定義が `workspace_required = true` / `root_markers = { "postgres-language-server.jsonc" }`。**プロジェクト直下にこのファイルが無いと attach しない**（単独 `.sql` では黙ったまま＝エラーも出ない）。使いたいプロジェクトで opt-in する設計。
5. **設定ファイル名は `postgres-language-server.jsonc`**（root_markers で確定）。これが LSP 起動トリガ兼 DB 接続設定。`db` セクションでスキーマ補完解禁。接続情報は **git に commit しない**（要 `.gitignore`）。

### ステータス

- 2026-05-26: 当初 `sql-lsp.lua` で **パッケージ名を `postgrestools` と誤記** → nvim 起動時に Mason が「パッケージ無し」エラー。registry / lspconfig 実定義を確認し `postgres-language-server` に修正・cmd 上書きも撤去。
- 2026-05-26（追記・真因判明）: 再起動でエラーが再発し続けた**本当の原因は Mason でも LSP でもなく、`sql-lsp.lua` のファイル末尾に `</content>` という不正タグが混入していたこと**（書き込み時のアーティファクト）。`</content>` の `/` が Lua のコードとして解釈され「`sql-lsp.lua:30: unexpected symbol near '/'`」= 構文エラー → プラグイン読込前に落ちるため `mason.log`/`lsp.log` には出ず、起動画面右上に "Failed to load plugins.sql-lsp" と表示。スクリーンショットで文言を確認して特定。同種の `</content>` 混入が `docs/` の 4 ファイル（cheatsheet / lang-workflows / practice-drills / vim-mental-model）にもあり除去済（md なので無害だった）。
  - 教訓: 「プラグインが読めない」系は **まず該当 .lua の構文を疑う**。`nvim --headless -c "lua assert(loadfile([[path]]))" -c "qa!"` で一発判定できる。ログに出ない＝読込前のパースエラー。
- 現状: `sql-lsp.lua` は `return {}` でクリーンに無効化（構文 OK を headless nvim で検証済）。SQL 作業は dadbod + sqlfluff + treesitter で回る。再有効化したくなったら、真因は単なる混入タグだったので**正しい設定（本項 1〜5）を入れれば素直に動く見込み**。

---

## 9. dadbod-ui で DB に繋いでも「中身が見えない」 → psql が PATH に無い

### 症状

`:DBUIToggle` で接続は出るが、展開してもテーブルが見えない／結果が出ない。「db postgres にしたけど見えない」。

### 原因

**vim-dadbod は PostgreSQL と話すのに `psql`（PostgreSQL クライアント）を内部で呼ぶ。** これが PATH に無いと、接続はできても問い合わせが空振りして中身が見えない。

実体調査（2026-05-26）:
- PostgreSQL 18 + PostGIS 3.6.2 は**インストール済・稼働中**（サービス `postgresql-x64-18` Running、5432 LISTEN）。pgAdmin 4 もあり。
- しかし `where.exe psql` が**見つからない** = User PATH に PostgreSQL の bin が無い。`psql.exe` の実体は `C:\Program Files\PostgreSQL\18\bin\psql.exe`。

> EDB / winget 版 PostgreSQL は **bin を自動で PATH に通さない**。これが Windows での dadbod 詰まりの定番。

### 対策

User PATH に `C:\Program Files\PostgreSQL\18\bin` を追記（`setx` は PATH を 1024 文字で切る事故があるため使わず、User スコープへ安全に追記）:

```powershell
$bin = "C:\Program Files\PostgreSQL\18\bin"
$userPath = [Environment]::GetEnvironmentVariable("Path","User")
if (-not ($userPath.Split(';') -contains $bin)) {
  [Environment]::SetEnvironmentVariable("Path", $userPath.TrimEnd(';') + ';' + $bin, "User")
}
```

そのあと **PATH 教訓どおり**:
1. **新規ターミナル**を開く（既存シェル・既存 WezTerm は旧 PATH のまま）
2. `where.exe psql` で実体確認（`...\PostgreSQL\18\bin\psql.exe` が出れば OK）
3. **WezTerm を完全再起動**（nvim は起動元ターミナルの環境を継承するため、古い WezTerm 配下の nvim には新 PATH が届かない）
4. nvim で `:DBUIToggle` → 接続展開 → テーブルが見えるか確認

接続が一覧に無ければ `:DBUIAddConnection` で追加（`postgresql://postgres:＜インストール時のパスワード＞@localhost:5432/postgres`）。

### ステータス

- 2026-05-26: User PATH に `C:\Program Files\PostgreSQL\18\bin` 追記済（Claude が実行・確認済）。**新規ターミナル + WezTerm 完全再起動**でユーザー側が `where.exe psql` と `:DBUIToggle` を確認するのが残タスク。

### 追記: 「見えない」の真因はもう一つあった ― 接続先 DB の間違い

PATH（psql）に加え、**接続先 DB を間違えていた**のが主因。ユーザーは dadbod を初期 DB `postgres`（空）に向けていたが、実データは **`kanro_db`**（水道管路 GIS 業務 DB・14 スキーマ・テーブル 500 超）にあった。空 DB を覗いていたので「見えない」。

対策:
1. `nvim/lua/config/options.lua` に `vim.g.dbs` を定義し **接続先を `kanro_db` に固定**（`:DBUIToggle` に「kanro_db (local)」が最初から出る）。URL は `postgresql://postgres@localhost:5432/kanro_db`（パスワードは書かない）。
2. 認証は **`%APPDATA%\postgresql\pgpass.conf`**（`localhost:5432:*:postgres:＜pw＞`）。psql/dadbod が無人で読む。
3. **検証済（2026-05-26）**: `psql -w -d kanro_db`（pgpass 経由・プロンプト無し）で接続成功・21 スキーマ取得。dadbod も同経路。残るは WezTerm 完全再起動のみ。

### ステータス（2026-06-18 CLOSE）

headless で全層検証し解決確定（backlog B3 CLOSED）:
- `where.exe psql` → PostgreSQL 18.3。**pgpass 無人接続成功**（`psql -U postgres -w -d kanro_db`）で **587 テーブル / 15 スキーマ**取得。MCP `mcp__postgres__query` でも 587/15 一致（別経路で裏取り）。
- nvim 実 config で `vim.g.dbs` = `kanro_db (local)` / `postgresql://postgres@localhost:5432/kanro_db`（user=postgres → pgpass 一致）。`:DBUI` コマンド存在・`vim-dadbod`/`-ui`/`-completion` 実体あり。
- 残るは GUI で `:DBUIToggle` のツリー目視のみ（下層が全通過のため飾り）。
- 罠（自戒）: 素の `psql -w -d kanro_db` は **OS ユーザー名で接続**するため pgpass(`postgres`)と不一致で `no password supplied`。dadbod と同条件にするには **`-U postgres` 明示**が必須。

> 教訓: dadbod で「接続は出るのに空」のときは **(a) psql が PATH にあるか (b) 接続先 DB 名が正しいか** の 2 点を必ず疑う。MCP（`mcp__postgres__query`）で実 DB の中身を確認すると DB 名の取り違えが一発で分かる。

---

## 10. MCP（postgres/playwright/notionApi）が `/doctor` で 3 件 timeout エラー

### 症状

- `/doctor` で postgres / playwright / notionApi の 3 つが `connection timed out after 30000ms`。
- だが `claude mcp list` では全部 ✓ Connected と出る（**1 個ずつ順に確認するため取りこぼす**）。
- 2026-06-16 のログで確定: その日の**最初の起動（16:44, コールド）で 3 つ同時に 30s timeout → 2 分後の再起動（16:46, ウォーム）では 3 つとも 2〜3 秒で成功**。

### 原因

`npx -y <pkg>@<ver>` は**バージョン固定でも起動のたびに npm レジストリへ解決問い合わせが走る**。3 つ同時のコールド起動（その日初回・npm キャッシュ冷え・ディスク冷え）で 30s 制限を超過する。2026-06-08 の「バージョン固定＋グローバル導入」対処は**ウォーム起動を 1.3s に縮めただけ**で、コールド timeout は残っていた。DB 到達・ブラウザ・トークンは無関係。

### 対策（恒久・採用）

**`npx` を完全に外し、グローバル導入済みパッケージの実体を `node <entry.js>` で直叩き**する。npx のレジストリ解決がゼロになり、コールドでも即起動（実測: postgres 172ms / playwright 432ms）。

`claude mcp` CLI で user スコープを surgical に書換え（`.claude.json` は巨大かつ casing 重複キーがあり手編集・JSON round-trip は危険なので CLI を使う）:

```powershell
$node = "C:\Program Files\nodejs\node.exe"
$nm   = "C:\Users\81809\AppData\Roaming\npm\node_modules"
# notion トークンは既存 config から読み出して保全（画面に出さない）
$tok  = (Get-Content "$env:USERPROFILE\.claude.json" -Raw | ConvertFrom-Json -AsHashtable).mcpServers['notionApi'].env['NOTION_TOKEN']

claude mcp remove postgres -s user; claude mcp remove playwright -s user; claude mcp remove notionApi -s user
& claude mcp add postgres   -s user -- $node "$nm\@modelcontextprotocol\server-postgres\dist\index.js" "postgresql://postgres:＜postgresのパスワード＞@localhost:5432/kanro_db"
& claude mcp add playwright -s user -- $node "$nm\@playwright\mcp\cli.js"
& claude mcp add notionApi  -s user -e "NOTION_TOKEN=$tok" -- $node "$nm\@notionhq\notion-mcp-server\bin\cli.mjs"
```

実体 entry は各 package の `package.json` の `bin` フィールドで確認（postgres=`dist/index.js`、playwright=`cli.js`、notion=`bin/cli.mjs`）。node は絶対パス推奨（MCP 起動コンテキストの PATH に依存しない）。

> パッケージ更新時は `npm i -g <pkg>@<新ver>` するだけ。**entry パスは変わらない**ので MCP 設定の再編集は不要。これも npx 版より楽。

### ステータス

- 2026-06-16: 3 サーバを node 直叩きへ移行・`claude mcp list` で全 ✓・直接起動を実測（172/432ms）。playwright も `0.0.75 → 0.0.76` に更新。**反映は次回 Claude Code 起動から**（`/doctor` で 3 件消えるか確認が残タスク）。
- **2026-06-18: 解決確認（CLOSE）**。MCP ログ（`mcp-logs-*/*.jsonl` の `debug` フィールド）実測で、当日初回コールド起動でも postgres 644ms / playwright 635ms / notionApi 392ms と全て sub-second 接続。06-16 朝の npx 版コールド（3 件とも 30s timeout）と対照になり、`npx→node 直叩き`の恒久対処が効いていると確定。`docs/backlog.md` の CLOSED へ転記済。
- 注意（別件・要確認）: notion トークンが config 上はまだ旧トークン（`ntn_***`）のままに見える。memory では 06-08 に「旧トークン（`ntn_***`）失効 → 新統合トークンに差し替え済」とあるが値が一致して見える。timeout とは無関係（接続成功＝プロセス起動成功で、401 は API 呼び出し時にしか出ない）。Notion が空応答／401 のときはトークン再発行と対象ページの Connections 追加を疑う。

### 教訓

- **MCP が「list では OK なのに /doctor で timeout」=同時コールド起動の競合**。`claude mcp list` の逐次 ✓ に騙されない。真偽は `%LOCALAPPDATA%\claude-cli-nodejs\Cache\<proj>\mcp-logs-<srv>\*.jsonl` の `Successfully connected in Nms` / `timed out` で確定する。
- **stdio 系 MCP は `npx` を介さず実体直叩きが最速・最安定**。npx は「未導入でも動く」利便性と引換えに毎回レジストリ解決コストを払う。常用するなら固定版グローバル導入＋直叩き一択。

---

## 11. 同名 `"LazyVim/LazyVim"` spec に `init` を複数書くと黙って 1 つしか動かない

### 症状

- markdown を開いても `conceallevel` が 0 にならない（実測 2 のまま）＝ `markdown.lua` の conceal オフ設定が効かない。
- 非 tokyonight カラースキームに対する「透過保険」ColorScheme autocmd（`colorscheme.lua`）も発火しない。
- エラーは一切出ない（黙って死ぬので気づきにくい）。

### 原因

`nvim/lua/plugins/` の複数ファイルが同じプラグイン名 `"LazyVim/LazyVim"` の spec に **それぞれ `init` を書いていた**（`colorscheme.lua` 透過保険 / `markdown.lua` conceallevel=0 / `markdown.lua` strip_md_bg の計 3 つ）。

lazy.nvim は同名 spec の fragment を**マージするが、`init`/`config` は `opts` のように合成せず last-wins（最後の 1 つだけ採用）**する。`opts`/`cmd`/`event`/`ft`/`keys` はリスト/テーブルマージされるが、`init`/`config` は metatable の `__index` チェーンでスカラ解決され、最も後ろの fragment の値だけが残る（`lazy.core.plugin` の `M._values` に init は含まれない）。fragment 順 = **ファイル名アルファベット順 → ファイル内の配列順**。

結果、`markdown.lua` 内の最後の init（strip_md_bg）だけが生き残り、他 2 つの init は一度も呼ばれていなかった。

### 対策

**同名 spec の `init` は 1 つに統合する**（衝突自体を消す）。`colorscheme.lua` の単一 `"LazyVim/LazyVim"` spec の init 内で、透過保険・conceallevel=0・strip_md_bg の 3 つの autocmd 登録をまとめて行うようにした。`markdown.lua` からは `"LazyVim/LazyVim"` spec を削除（render-markdown 無効化と nvim-lint の spec は別プラグインなので残す）。

> ❌ **`config/autocmds.lua` への移設は今回は不適**。autocmds.lua は **VeryLazy で読まれる**ため、そこで `VimEnter` autocmd を登録しても VimEnter は既に発火済みで動かず、`ColorScheme` も既にロード済テーマに fire しない。init は colorscheme ロード前に登録される必要がある（strip_md_bg が VimEnter を「決定打」にしている理由）。よって init 集約が正解。

### 検証

```bash
nvim --headless probe.md -c 'lua vim.defer_fn(function() print(vim.wo.conceallevel) vim.cmd("qa!") end,1200)'   # → 0
# ColorScheme autocmd 一覧に透過保険 + strip_md_bg の両方が出ること
```

### ステータス

- 2026-06-16: `colorscheme.lua` に 3 autocmd を集約・`markdown.lua` の重複 spec を削除。headless で conceallevel=0・ColorScheme autocmd 8 件を確認。各 spec ファイルに「init を分けて書くな」と注記済。

### 教訓

- **同名プラグイン spec に `init`/`config` を分散させない**。複数の起動時処理が必要なら 1 つの init に集約するか、別々の一意なプラグイン名にぶら下げる。`opts` は安全にマージされるが `init`/`config` は last-wins で黙って消える。

---

## 12. あるペインだけ入力が効かなくなる → 修飾キー stuck（勝手に復活）

### 症状

- WezTerm で**フォーカス中のペインのキー入力が効かなくなる**（別ウィンドウは無事）。
- **stuck はウィンドウ単位**: 同一ウィンドウ内なら複数ペインが「同時に死んだ」ように見える（2026-07-06 に 2 ペイン同時凍結 → 両方修飾タップで復活、を実測。1 個の stuck で説明がつく）。**別ウィンドウ同士で同時発生**した場合のみ別要因（compositor/GPU 停滞等）を疑う。次回発生時は「同一ウィンドウか別ウィンドウか」を 1 行記録すること。
- しばらくすると**勝手に復活**する（何をして直ったか本人も不明なことが多い）。
- ペイン/プロセスは全て生存（`wezterm cli list` で全ペイン正常・`is_zoomed:false`・key_table 暴発もなし＝コピーモードでもない）。

### 原因

**修飾キー（Ctrl/Shift/Alt/Win）の key-up を WezTerm が取りこぼし、「押しっぱなし」状態のまま**になっている。修飾キーを押したまま**別ウィンドウへフォーカス移動**（Alt+Tab、別ウィンドウクリック、グローバルショートカット）すると、key-up イベントが別ウィンドウに飛んで WezTerm に届かない。以後そのウィンドウでは普通のキーが「Ctrl+○」等のショートカット扱いになり、**入力が効かないように見える**。もう一度その修飾キーを押して離すと状態がクリアされる＝「勝手に復活」の正体。

WezTerm × Windows の**積年の既知問題**。`20260117` 系（最新）でも残っており、`clear_modifiers_on_focus_loss` のような設定フラグは存在しない。**コードでは直せない**（API で stuck 状態を強制クリアできない）。

### 切り分け手順（次回発生時・5 秒）

1. **Ctrl・Shift・Alt・Win を 1 回ずつ単独でタップ** → 即復活すれば**修飾 stuck 確定**（本項）。
2. 直らなければ **半角/全角で IME OFF** → 適当キー（IME 変換 stuck の切り分け＝地雷 #1 の亜種）。
3. それでもなら**そのペインをマウスでクリックして再フォーカス**。

### 対策

| 種別 | 内容 |
|---|---|
| 恒久（運用） | 固まったら **修飾キーを 1 回タップ**（正規の直し方） |
| 予防 | 修飾キーを**押したまま Alt+Tab しない**（離してから切替）。頻度が激減 |
| コード修正 | 無い（追う価値低） |

### ステータス

- 2026-07-02: 4 ペイン（全 claude セッション）運用中に 1 ペインの入力不能が発生 → **Ctrl/Shift/Alt/Win タップ（切り分け手順①）で復活し、修飾キー stuck と確定**。`wezterm cli list` で全ペイン生存を確認済。設定バグではなく OS レベルの入力状態 stuck。
- 2026-07-06: **2 ペイン同時凍結** → 片方は即タップで復活、もう片方もフォーカスし直して再タップで復活（フォーカスした状態でタップするのが肝）。同時多発は「stuck がウィンドウ単位」の性質と整合。
- 2026-08-20: 「**画面を切り替えた時**にペインがバグって文字入力できなくなる」と再発の報告。「画面切替時」という発生条件自体が本項の原因（修飾キーを押したままフォーカス移動 → key-up 取りこぼし）と完全に一致する。**wezterm.lua（Lua 設定）は無関係**: config にはキーの修飾子状態を触る API が無く、同じ設定でも他ウィンドウは無事（入力不能がウィンドウ単位で分かれる）ことが設定非起因の証拠。切り分け手順①（修飾キータップ）で直るなら本項、直らなければ #13。
- 2026-07-06 上流裏取り（監査）: 最新 nightly（2026-06-27）まで追っても key-up 取りこぼしの修正・緩和フラグは**存在しない**（関連 wezterm/wezterm#4621 も open のまま）＝**アップグレードでは直らない**。運用回避（タップ）継続が正解。

### 教訓

- 「1 ペインだけ入力不能 → 勝手に復活」= **ほぼ修飾キー stuck**。まず修飾キーをタップさせる。設定を疑う前に `wezterm cli list` で全ペイン生存・非 zoom・非コピーモードを確認すれば、config 側の犯人探しに時間を溶かさずに済む。

---

## 13. あるペインだけ入力不能 → 修飾キータップで直らない版（Claude Code TUI の描画 wedge）

> #12（修飾キー stuck）と**症状が似ているが別物**。#12 の直し方（修飾キータップ）が効かなかったらこちら。

### 症状

- **特定の Claude Code ペイン**（アイドル ✳）だけキーボード入力を受けつけない。
- **勝手に画面下部へスクロール**する／末尾に貼り付いたまま。
- `Ctrl/Shift/Alt/Win` の単独タップ（#12 の対処）でも**直らない**。

### 切り分け（`wezterm cli get-text` で中を覗く）

```powershell
wezterm cli list --format json | ConvertFrom-Json | Where-Object { $_.pane_id -eq <N> } | Format-List pane_id,is_zoomed,cursor_visibility
wezterm cli get-text --pane-id <N>
```

2026-07-03 の実例では、入力不能ペインの中身が:

```
 Esc to cancel · Tab to amend · ctrl+e to
 explain
（以下、本文は空白）
```

で `cursor_visibility: Hidden`。これは **Claude Code の TUI（Ink/React 製）が何らかのオーバーレイ状態で描画 wedge している**状態。OS の修飾キー stuck ではなく、**そのペインの Claude プロセス側の TUI 状態**が原因。

### 対策（ユーザーの直接操作＝これが確実）

上から順に:

1. **マウスでペイン内を物理クリック**してフォーカス（クリックは focus/修飾 stuck を迂回）
2. **`Esc` を1〜2回**（フッターの "Esc to cancel" が正規の脱出）→ `❯` プロンプトに戻る
3. 戻らなければ **`Ctrl+C`** 1回（現在処理の割り込み）
4. それでも wedge なら最終手段: **そのペインを閉じて、同じ cwd で `claude --continue`**（セッション＝会話は復元される。ペインだけ作り直す）

### 🚫 やってはいけない: Claude（アシスタント）側からの遠隔修復

2026-07-03 に遠隔修復を試みて**逆効果**だったので明記する:

| 遠隔手段 | 結果 |
|---|---|
| `wezterm cli send-text`（Esc/文字を注入） | **Claude Code の TUI に入力として届かない**。send-text は「paste 扱い」で送るが、Claude Code は bracketed-paste モードのため注入文字をキーストロークとして拾わない。**正常なペインでも `a` が composer に出ない**ことで確認済 |
| `wezterm cli zoom-pane`（SIGWINCH 再描画狙い） | wedge を解けないうえ **mux の CLI 応答をデッドロック**させた。以後 `wezterm cli list` すら 8s timeout（exit 124）。ハングした `wezterm.exe`（**`wezterm-gui.exe` ではない** client プロセス）を kill しても mux は復旧せず |

重要: **この mux ハングはユーザーのキーボード入力には影響しない**（GUI のキー処理は別系統で生きている）。影響は「Claude の遠隔操作」だけ。だが遠隔で直そうとすると副作用が出るので、**入力不能ペインの復旧は必ずユーザーの直接操作で行う**。mux は放置すれば回復するか、wedge ペインが解消すれば戻る（GUI 再起動は全セッションを閉じるので不可）。

- kill してよいのは `wezterm.exe`（CLI client 残留）だけ。`wezterm-gui.exe`（実ウィンドウ本体・複数モニターで複数存在しうる）は**絶対 kill しない**。判別: `Get-Process wezterm*` で ProcessName と StartTime を見る。

### ステータス

- 2026-07-03: 4 ペイン運用中、アイドルの Claude ペイン（Instagram-project-v2）が入力不能＋末尾自動スクロール。修飾キータップで直らず。`get-text` で "Esc to cancel" オーバーレイの wedge と特定。**遠隔修復（send-text / zoom-pane）は不発かつ mux CLI をデッドロックさせたため打ち切り**。復旧はユーザーの直接操作（クリック→Esc→Ctrl+C→最終 `claude --continue`）に一本化。頻発するとの申告。backlog **W3** に登録。

### 上流の正体（2026-07-06 監査で裏取り）

anthropics/claude-code に**同型バグ報告が多数**あり、これは **Claude Code 本体（Node/Ink TUI）の不具合クラス**: #20572（spinner 静止・入力不能・Esc 無効、イベントループのデッドロック疑い）、#25286（全キー無視）、#22970（Windows で起動直後から入力層フリーズ）、#23211（**Windows Terminal でも発生＝ターミナル非依存。v2.1.30 の regression が版更新で修正された実例**）。複数 OS・複数ターミナルで再現しており **wezterm 固有ではない**。

→ 対策は 2 つだけ: **(1) claude 本体をこまめに更新する**（版依存が実証済）。**(2) wezterm 側の設定変更（GPU レンダラー含む）で直そうとしない**（効果ゼロ。#14 参照）。W3 発生時は `claude --version` をこのステータス欄に併記して版依存を特定する。

### 教訓

- **#12 と #13 の分岐点は「修飾キータップで直るか」**。直れば #12（OS の修飾 stuck）、直らず `get-text` にオーバーレイが見えたら #13（Claude TUI の描画 wedge）。
- **入力不能ペインを Claude（アシスタント）に遠隔で直させようとしない**。send-text は Claude TUI に届かず、pane 操作系は mux を wedge させるリスク。人間の直接操作が最短・最安全。

---

## 14. GPU レンダラー（WebGpu）は試して不採用 → 既定 OpenGL のまま

### 経緯

- 2026-07-03: 凍結問題の対策候補として `config.front_end = "WebGpu"` + `config.webgpu_power_preference = "HighPerformance"` を wezterm.lua に追加（Optimus 構成: Intel iGPU + RTX 3050 で省電力側 GPU が選ばれる可能性への対処）。**未コミットのまま 3 日稼働**。
- 2026-07-06: 全体監査の stability 次元で上流裏取り → **不採用と決定し削除**。

### 不採用の根拠

1. **凍結 2 種はどちらも GPU 非起因**: #12（修飾 stuck）は GPU 変更**前**の 07-02 に初発、#13 は Claude Code 本体のバグクラス。つまり WebGpu 化は何も直さない。
2. **WebGpu は同型環境で故障報告が複数**（いずれも open）:
   - wezterm/wezterm#4278: Win11 + Optimus（iGPU+RTX）で WebGpu のみ間欠入力ラグ → **OpenGL で完治**
   - #4502: Win11 + NVIDIA で **WebGpu だと `window_background_opacity` が壊れる**（本環境の透過 0.95 直撃）
   - #7611: **本機と同一ビルド**（20260117）で G-SYNC 誤発動 → TUI 中マウス激重（`max_fps` 指定でも無効）
3. wezterm 本家も WebGpu を既定化した直後に **OpenGL へ差し戻した**経緯あり（公式 front_end doc: "The default for front_end is again OpenGL"）。

### 対処

- **Optimus のアダプタ固定が必要なら Windows 設定 > グラフィックス で `wezterm-gui.exe` を「高パフォーマンス」指定**（config 変更不要でアダプタ選択の目的を達成できる）。→ backlog **B7**
- wezterm 更新判断: 最新 nightly に **IME 半角/全角トグル × ペイン分割のクラッシュ修正（#7529）**があり本ユーザーの操作パターンに直接関係するが、W2/W3 は直らないため**据え置き**。IME トグル起因のクラッシュを 1 度でも観測したら GitHub releases から直接更新（winget の nightly はハッシュ不一致報告 #7623/#7713 あり）。

### 教訓

- 「調子が悪い → GPU/レンダラーをいじる」は本環境では**筋が悪い**。凍結の正体は #12（OS 入力状態）と #13（Claude 本体）で確定しており、レンダラー変更はどちらにも効かず新しい故障モード（入力ラグ・透過破損）だけ持ち込む。
- 挙動に効く設定変更は**その日のうちにコミット + backlog 記録**（symlink 運用では未コミットでも live に効いてしまい、`git checkout` 一発で黙って巻き戻るドリフト状態になる）。

---

2026-09-14 完了確認（B7 CLOSED）: Windows設定によるWezTermのGPU高パフォーマンス固定について、ユーザーが「b7ok」と確認。既定OpenGLでの運用を継続する。

## 15. `powershell/profile.ps1` が一度も読まれていなかった → WezTerm の既定シェルが cmd.exe

### 症状

2026-07-16、「対話起動を既定で Remote Control 化する」ために `profile.ps1` に `claude` ラッパーを実装（`3d9475b`）したのに、**起動しても Remote Control にならない**。

### 原因（実プロセスで確定）

`wezterm.lua` に `default_prog` が無く、WezTerm は **Windows 既定の cmd.exe** を起動していた。プロセスツリー実測:

```
wezterm-gui.exe (4656)
 └─ cmd.exe ×6          ← WezTerm の既定シェル
     └─ claude.exe ×5   ← 稼働中の全 Claude セッション
```

pwsh は 1 つも走っていない（statusline の `-NoProfile` 実行を除く）。つまり `$PROFILE` → `profile.ps1` の dot-source が**発火する機会そのものが無く**、`claude` ラッパーだけでなく `repo`/`v`/`vrepo`/`kanro`/`remote`/`usage` の**全関数が最初から死んでいた**（2026-06-18 の B5 新設以来）。README/CLAUDE.md の「シェル: PowerShell（cmd.exe は使用しない）」とも矛盾していた。

**教訓**: 「シェル関数を書いた」は「シェルがそれを読む」を意味しない。プロファイル方式の実装は**プロセスツリーで親シェルを実測**してから信じる（`Get-CimInstance Win32_Process`）。

### 対処

1. `wezterm.lua` に `config.default_prog = { "pwsh.exe", "-NoLogo" }` を明示（`-NoProfile` は付けない＝付けると独自コマンドが全滅）。
2. Remote Control の自動接続は**シェル層でやらない**。`~/.claude/settings.json` の `"remoteControlAtStartup": true` が正解（下記 #16）。ラッパーは撤去した。

### 副次的な地雷: 実行中インスタンスには反映されない

`automatically_reload_config = true` でも、**`default_prog` の変更は稼働中の WezTerm に反映されなかった**（実測: 編集 1 分後も `wezterm cli spawn` は cmd.exe を起動）。config は symlink 経由（`~/.config/wezterm/wezterm.lua` → repo）で、ウォッチャは repo 側の書き込みを拾えていない疑いが濃い。

検証は**独立プロセス**で行える（既存ウィンドウを壊さない）:

```powershell
wezterm --config-file <repo>\wezterm\wezterm.lua start --always-new-process
# → 子プロセスが pwsh.exe なら OK。実測で cmd.exe → pwsh.exe を確認
```

→ **反映には WezTerm の完全再起動が必要**。

---

2026-09-14 解決確認（B8 CLOSED）: 稼働中WezTerm直下のシェルはpwsh -NoLogo、新規PowerShellでrepo/v/usage/remoteを認識。ユーザーも実機状態を「概ね問題なさそう」と確認。完全再起動の確認待ちは終了。

## 16. Remote Control を全セッションで自動接続にする → `remoteControlAtStartup`（シェル層でやらない）

### 結論

`~/.claude/settings.json` に **`"remoteControlAtStartup": true`** を入れる。これだけで、起動経路（cmd / pwsh / 別ランチャ）に**一切依存せず**全対話セッションが Remote Control になる。

### 根拠（claude.exe 2.1.211 の実体から確認）

公式 docs には「`/config` に *Enable Remote Control for all sessions* トグルがある」とあるが**キー名は非公開**。バイナリから特定した:

```js
// zod スキーマ（settings）
remoteControlAtStartup: A.boolean().optional()
  .describe("Start Remote Control bridge automatically each session")

// 読み取り: settings.json が優先・レガシー config にフォールバック
function HAo(){ return zL()?.settings.remoteControlAtStartup ?? Et().remoteControlAtStartup }

// 起動時の判定（At = --remote-control フラグ / U0e() = 上記設定）
Bg = !(ra()||Boolean(Re)) && !ut(process.env.CLAUDE_CODE_REMOTE) && (At || U0e())
```

→ 設定 `true` は **`--remote-control` を毎回付けたのと等価**。同じ family の `inputNeededNotifEnabled`・`agentPushNotifEnabled` が既に settings.json で機能していることとも整合。

### 注意

- **既存セッションには遡及しない**（次の起動から）。
- セッション名の接頭辞は既定 **hostname**。当日日付にしたい時だけ `remote` 関数（`20260716-fix-bug`）を使う。設定側で日付にはできない（`env` は静的なため）。
- 無効化キーは別物: `disableRemoteControl` / `CLAUDE_CODE_DISABLE_REMOTE_CONTROL=1`。
- `claude config get/list` は**サブコマンドとして既に存在しない**（引数がプロンプトとして解釈され、普通にセッションが走って課金される）。設定確認は `/config` かファイル直読で。

---

## 17. Codex Remote Control のWindows自動起動

### 症状

Codex CLI 0.154.0 でログオン時の自動起動を設定すると、公式コマンドが次の理由で終了する。

- `codex remote-control`: `socket directory is not private to the current user`
- `codex remote-control start`: `host Job Object prevents daemon detachment` または daemon 停止時のアクセス拒否

### 原因

前景コマンドは `C:\tmp\codex-rc-*` を通常の一時ディレクトリとして先に作った後、Windows側で「保護済み・現ユーザーだけ・継承可能ACEが1個」という厳密なDACLを要求する。作成済みディレクトリは継承ACLになるため検証を通らない。管理デーモン方式は親プロセスの Job Object から子を分離できることが前提で、Codexセッションやタスクスケジューラからは失敗する。

### 対処

`Codex/register-remote-control-task.ps1` でユーザーのログオンタスクを登録し、タスクから次を foreground 常駐させる。

```powershell
codex app-server --remote-control --listen ws://127.0.0.1:14567
```

待受は localhost 限定。タスク状態が `Running`、`http://127.0.0.1:14567/readyz` が HTTP 200 なら起動完了。ログは `~/.codex/logs/remote-control.log`。

2026-09-11 実機確認: タスクは `Running`、`127.0.0.1:14567` は `Listen`、`/readyz` は HTTP 200。自動承認は別設定で、`~/.codex/config.toml` の `approval_policy = "on-request"` と `approvals_reviewer = "auto_review"` を使用する。

2026-09-14 更新: ユーザーの再依頼により、自動承認は `approval_policy = "never"` + `sandbox_mode = "danger-full-access"` の確認なし実行へ変更。既存セッションは再起動まで以前の権限のまま。

2026-09-15 更新: 実際の `config.toml` は `sandbox_mode = "workspace-write"` に戻っていた。ユーザーの判断で、こちらを正とした（`approval_policy = "never"` は維持）。経緯は #27。

---

## 18. Codex の status_line は項目を増やしても1行のまま

### 症状と原因

`[tui].status_line = ["model-with-reasoning", "context-remaining", "current-dir", "git-branch"]` を設定しても、4段ではなく4項目が横1行に並ぶ。Codexの設定値は「行」ではなく内蔵フッター内の「項目」の配列で、外部コマンドや複数行を描画する機能は現行版にない。

### 対処

内蔵フッターを `status_line = []` で非表示にし、WezTermの下端5セルを専用ペインとして分割する。

- `Ctrl+Shift+N`: Codex本体と4段ステータスを組にして新規ウィンドウで起動
- `Ctrl+Shift+Y`: 選択中の既存Codexペイン下端へ4段ステータスを後付け

専用ペインでは `Codex/statusline.ps1 -Watch` がrollout JSONLを読み、Claude版と同じ4段構成を2秒間隔で更新する。Codex本体の入力フォーカスは上側へ戻し、下側は5セル固定なので通常操作を妨げない。

2026-09-14 実機確認: 稼働中Codexの下端へ5行高のペインを追加し、モデル/effort、context/5h/7d、cwd、Gitの4行を読み取り確認。現在のセッションは `-SessionId` で固定した。未指定時は同じcwdの最近更新されたセッションを使うため、同じリポジトリの並列セッションでは表示対象が切り替わり得る。既存Codexの内蔵1行フッターは再起動まで残る場合がある。

同日の点滅修正: 更新ごとに全画面消去してからログを読む処理で、一時的に空白になっていた。全画面消去を撤去し、情報取得後に変更された行だけを一括描画する方式へ変更。

同日の再開時の復旧: 前回の表示専用ペインだけが別タブに残り、新しいCodexタブには表示がなかった。旧表示ペインは前回のSessionIdへ固定されていたため、現在のセッション用に下端5セルの表示を作り直し、旧表示ペインのみ終了した。タブの閉じるボタンを有効化し、`Ctrl+Shift+W` はタブ全体、`Ctrl+Shift+Alt+W` は選択中ペインのみを確認付きで閉じるよう明示した。Codexを通常のシェルから再開する場合は、その新しいペインで `Ctrl+Shift+Y` を使う。


## 19. Codex並列セッションの表示混線とスキルアイコン警告（2026-09-14）

旧表示はcwdの最新rolloutを推測する方式で、同じリポジトリの並列セッションを区別できなかった。`Codex/session-status.ps1` とSessionStart/SessionEndフックでCLI PID・WezTerm pane ID・thread UUIDを結合する方式へ変更した。起動直後は端末タイトルで捕捉し、最初のターンで完全UUIDへ更新する。再開・終了も表示へ追従し、表示専用タブを残さない。モデル/effortは現在のタイトル、cwd/contextは対象rollout、Gitはそのcwdから取得する。UUIDが曖昧な場合は `unavailable` とし、別セッションを選ばない。

同cwd・異なるモデルの空セッション2個に各5セルの独立表示が作られることを実機確認した。検証用タブ・ウィンドウはすべて閉じ、他業務の4ペインは維持した。現在のCodex表示も5セルへ戻した。今後の回帰確認は `python Codex/test-session-status.py` でGUIを開かず8件（混線・不存在・省略UUID・衝突・0トークン・cwd・モデル即時更新・thread切替/終了）を検証する。

稼働中WezTermはsymlinkの正本を編集してもreloadしなかった。リンクの属性日時だけを更新しても反映せず、検証したsymlink自身を同ディレクトリ内で一時改名して直ちに戻すとreloadを確認できた（セッションの再起動なし）。設定には正本Luaパスを `add_to_config_reload_watch_list` へ追加し、以後の正本編集を監視する。イベントハンドラがreloadで消えない既知仕様は残るが、自動表示はPID/ペインの表示タイトルと共有throttleで重複を避ける。

スキルの実際の警告はExcelプラグインの `interface.icon_small/icon_large` が許可されたplugin/assets外を指していたこと。`repair-skill-icons.ps1` はアイコンをplugin/assetsへコピーし参照を修正する。修復後にCodexの `skills/list` を当リポジトリと他業務4リポジトリで実行し、読み込みエラー0を確認した。キャッシュ更新で再発した場合は同スクリプトを再実行する。

セットアップと正確な寿命/データ仕様は `Codex/README.md`、`Codex/statusline-spec.md` を参照。


同日の配置修正: Codex本体を分割すると旧表示が元のタブ最下段へ残り、表示ペインを選んで分割すると5行のシェルが出来ていた。ownerと表示の幾何情報を照合し、違う場合は既存表示だけをowner直下5セルへ移動する監視を追加。既定の分割キーは表示からownerへ対象を戻す。現状の2つのCodex表示を各owner直下に置き直し、ユーザーが開いたシェルは保持した。GUIを増やさず、配置検証を加えた回帰9件成功。

`? for shortcuts` はCodexの内蔵操作案内。status_lineを空にしても残る。composer.toggle_shortcutsを空配列にすると当該案内と `?` ヘルプoverlayが無効になる。設定正本statusline.tomlとinstallerへ追加しユーザー設定へ反映。既存CLIは次回起動時に反映するため、進行中のセッションを終了しない。


## 20. 自作contextとCodex内蔵の残量が一致しない（2026-09-14）

自作はrolloutのlast_token_usage.total_tokens/model_context_windowを使用率として表示していたが、Codex内蔵context残量とは計算・更新の扱いが一致しない。ユーザー判断でモデル＋effort・context-remaining・thread-nameを内蔵フッターへ移行した。名前は `/rename <名前>`。自作は制限/cwd/Gitの3行、下端4セル。installerとstatusline.tomlへ記録しユーザー設定にも反映。既存CLIの内蔵フッターは次回起動、または `/statusline` から項目を選択して反映する。既存の自作監視プロセスも次回起動で新しいスクリプトを読む。実機反映確認はB9へ集約する。


2026-09-14 実機確認（B9 CLOSED）: 現在のセッションでnever + danger-full-access、ユーザー設定で内蔵モデル/effort/context/名前とshortcuts非表示を確認。ユーザーが表示・動作を概ね問題なしと確認し、#17〜#20の次回起動確認待ちは終了。

## 21. スキル説明短縮警告・コピーモードの強調不足（2026-09-14）

`Skill descriptions were shortened to fit the skills context budget` はスキルの読込失敗ではなく、説明文の総量超過。アイコン参照修復では解消しない。ユーザー設定のclaude-cowork業務プラグイン14個（apollo/bio-research/brand-voice/common-room/cowork-plugin-management/customer-support/finance/human-resources/legal/marketing/operations/product-management/sales/slack-by-salesforce）を無効化し、開発・データ・デザイン・検索・文書・ブラウザ系を維持した。削除はしていない。`codex debug prompt-input hi` の新しいプロンプトで短縮警告・予算超過警告が無いことを確認。既存CLIの表示は次回起動で確認する。

コピーモードの選択色を黄背景/黒文字に明示し、マウス併用時のactive/inactive highlightも指定した。Shift+VとSpaceの選択バインドを追加。copy_mode中はLua側のCodex表示自動追加を止め、設定が同じ場合はset_config_overridesを呼ばない。黄色カーソルはSteadyBlockにする。CopyModeへ入るだけでは選択は始まらない。行コピーはIME OFF → Ctrl+Shift+X → Shift+V → 矢印 → Enter。Luaロードとshow-keysは成功。実機での強調・安定性はB11で確認する。既存の別プロセスによる表示配置修復と旧イベントハンドラはこの変更だけでは停止しない。

2026-09-14 実機確認（B11 CLOSED）: CopyModeの黄背景選択・コピーについてユーザーが「概ね問題なさそう」と確認。再発時は本項を起点に調査する。

## 22. Codex Remote Controlタスクとデスクトップが競合（2026-09-14）

タスクはReady、14567の待受無し。起動し直すとHTTP /readyzは200だったが、RPC `remoteControl/status/read` はerrored。logs_2.sqliteのremote_controlログでHTTP 409 `Remote app server already online` を確認。デスクトップ（ChatGPT.exe子のapp-server）が同じinstallation/server登録でConnectedとなっており、タスク側が競合した。現在のWezTerm CLIは別PIDのローカルサーバーで動作しているため、デスクトップの接続成功だけではこのCLI会話の自動接続を証明できない。

今回起動した競合タスクだけを停止し、稼働中デスクトップ/CLIは維持した。HTTP 200は常駐サーバーの起動確認に限り、Remote Control接続完了の根拠にはしない。今後CLIを常駐サーバーへ`--remote ws://127.0.0.1:14567`で接続するか、デスクトップ側を残すかの選択をユーザーへ提示。B10で回収する。前回#17の「Remote Control接続済み」の扱いはこの確認で訂正する。


#22 更新（同日、CLI中心の方針で解決）: ユーザーがデスクトップのRemote ControlをOFFにし、常駐側RPC connectedを確認。CLI起動をstart-codex.ps1へ一本化し、PowerShell codex関数とCtrl+Shift+Nから共通サーバーへ--remote接続する。cwdを明示し、resume/fork/agentsも同経路。管理コマンド/exec/help/versionは素通し。未起動時はタスク開始、RPC connectedを確認してから対話起動。タスクをStartWhenAvailable付きで再登録しRunning/connectedを確認。PTYで新しいthread UUIDとモデル/effort/cwd/YOLOを確認、プロンプト送信無し。B10 CLOSED。既存CLIはローカルサーバーのままなので次回起動または共有サーバーへresumeで反映。

#22 追記（同日14:49、「スマホから見えない」再発）: 常駐サーバーはRPC `connected` で正常。原因は**CLI側**。WezTermのpwsh（9:08起動）が `codex` 関数追加（profile.ps1 11:25更新）より前のシェルだったため、13:51の `codex` が素の `codex.exe`（`--remote` 無し・プロセス内ローカルサーバー）で起動し、共有サーバーの `thread/list` では全スレッド `notLoaded`＝スマホに出るライブ会話が無かった。判定: `Get-CimInstance Win32_Process` で codex.exe のコマンドラインに `--remote ws://127.0.0.1:14567` があるか。復旧: そのCodexを終了 → 同ペインで `. $PROFILE` → `codex resume --last`（新規タブならそのまま）。Claude側からTUIへのキー送信・プロセスkillはしない（#13と同じ理由）。

#22 恒久対処（同日、ユーザー要望「Claude Codeと同じ仕様に」）: Codex 0.154.0 には `remoteControlAtStartup` 相当が無い（TUIに `--remote-control` 無し・`codex features list` の `remote_control` は `removed`）。そこで**profile関数を撤去し、`codex.exe` と同じフォルダへ `codex.ps1` シムを配置**（`Codex/install-codex-shim.ps1`）。PowerShellは同一PATHフォルダ内で.ps1を.exeより先に解決する（スクラッチで実測）ため、PATH・プロファイルの読込時期に依存せず**既存シェルでも**次の `codex` から共有サーバー経由になる。検証: `pwsh -NoProfile` で `Get-Command codex` → codex.ps1、`codex --version` とパイプ入力はexeへ素通し（exit 0）、インストーラは冪等。Codex更新でbinが置換されても `remote-control.ps1` がログオン時に再配置。対象外: cmd.exe（PATHEXTで.exe優先）・exeフルパス直接起動・デスクトップアプリ。

2026-09-14 実機確認（B12 CLOSED）: 現在のCLIが共有サーバー経由でresumeしていることをプロセスで確認後、ユーザーがスマホに現在の会話が「表示されてる」と確認。シムの対話起動・スマホ表示の確認待ちは終了。

## 23. DiXiM USBソフトの「引数が正しくありません」（2026-09-14）

ユーザー画像のウィンドウはdixim-security-endpoint-usb。実プロセスはTemp/DiXiM Security Endpoint for USB@E/dixim-security-endpoint-usb.exe -nocopy、DigiOnの署名Valid、版1.0.0.61。接続中のBUFFALO RUF3-KEV、E: UTILITIES/OPEN_KEV.exe/DiXiMSecurityEndpointと一致する。USB付属のウイルスチェックソフトが発生元で、Codex/WezTermのエラーダイアログではない。

同ソフトのログではD:/E:のDBT_DEVICEREMOVECOMPLETEの直後にBackupDir() failedが反復し、bootDriveLetter:E drive not foundも記録されている。USBの取り外し/再認識時に保存先を失う状態が候補。ただし画像の引数エラーを直接記録した行は見つからず、同じ根本原因とは確定できない。まず安全な取り外し後にPC本体のUSBポートへ差し直して切り分ける。継続する場合はこの版・画像・USBログをBUFFALOサポートへ提示。認証/隔離データやTemp一式を削除する処置、ウイルスチェックの無効化は実施していない。製品仕様: https://www.buffalo.jp/press/detail/20250108-01.html

## 24. `hi` の開始リマインダー（UserPromptSubmit フック）が文字化けして届く（2026-09-15）

### 症状

`hi` で開始したとき、フックの追加指示が `�Z�b�V�����J�n�v���g�R��` のように化けて Claude に届く（2026-09-14 の `hi` で実物を確認。/doctor で発見）。ファイル読込の指示が読めないため、GO ゲートが CLAUDE.md 本文頼みになっていた。

### 原因

フックとして起動された pwsh は、標準出力を**コンソールのコードページ（CP932）**で書き出す。Claude Code はフックの出力を **UTF-8** として読む。`.claude/hooks/session-start-reminder.ps1` の `ConvertTo-Json` は日本語をそのまま出力していたため、CP932 のバイト列が UTF-8 として解釈されて化けた。スクリプトファイル自体の文字コード（BOM 無し UTF-8）は無関係。手元の pwsh で直接実行すると OutputEncoding が utf-8 なので、再現しない点に注意。

### 対処

`ConvertTo-Json -Compress -Depth 10 -EscapeHandling EscapeNonAscii` に変更した。日本語を `\uXXXX` にエスケープし、JSON を ASCII だけにすれば、コードページに関係なく壊れない。

検証: `cmd /c "chcp 932 & echo {""prompt"":""hi""} | pwsh -NoProfile -NonInteractive -File <hook>"` で、出力が ASCII のみ（1,555 文字）であること、`ConvertFrom-Json` で元の日本語に戻ること、`hi` 以外のプロンプトでは出力が空であることを確認。

### 教訓

- Windows で日本語を出力する pwsh フックは、**JSON を EscapeNonAscii にする**か、スクリプトの冒頭で `[Console]::OutputEncoding = [Text.Encoding]::UTF8` にする。
- 同じ /doctor で見つかった他リポジトリのフック問題 2 件は、各セッションに依頼済み。
  - 仕事のリポの 1 つ: `args` で相対パス `.claude/hooks/hi-gate.ps1` を渡しているため、作業フォルダがリポジトリ直下でないと exit 64 になる。`${CLAUDE_PROJECT_DIR}` を使う形への修正を依頼。→ **2026-09-15 修正済（`1c5d915`・本人承認）**。リポジトリ外から実行して、旧形式の再現・新形式の exit 0・挨拶以外で沈黙を確認済み。常に失敗していたのではなく、作業フォルダ依存だった（リポジトリ直下で起動したセッションでは発火していた）。
  - Instagram-project-v2: `norm_sweep.py` が単独 1.7 秒のところ、SessionStart の 8 本同時実行で 5〜11 秒かかり、compact のたびに走っている。matcher "startup" 化などを依頼。

## 25. コピーモードにすると背景（透過・backdrop）が点滅して消える（2026-09-15）

### 症状

Claude Code のペインで `Ctrl+Shift+X`（コピーモード）に入ると、ウィンドウ背景が点滅したり、消えたりする。#21（B11）で選択色を足した後に報告された。

### 原因

`update-status` ハンドラが、`json_encode(window:get_config_overrides()) ~= json_encode(overrides)` で「変わった時だけ `set_config_overrides`」としていた。ところが **Lua テーブルのキー順は不定**で、コピーモード中の override は入れ子の `colors`（選択色・カーソル色・tab_bar）を持つため、文字列比較が毎回不一致になる。Claude の TUI は常に再描画するので `update-status` が頻繁に発火し、そのたびに override が再適用され、`win32_system_backdrop`・透過が張り直されて点滅していた。通常時は `window_background_opacity` の 1 キーだけなので、比較がたまたま一致して目立たなかった。

### 対処

比較をやめ、**モード（copy/normal）が切り替わった時だけ** `set_config_overrides` を呼ぶようにした。状態は `wezterm.GLOBAL["override_mode_<window_id>"]` に持つ（reload を跨いで残る。入れ子テーブルへの書き込みは反映が不確かなのでフラットなキーにした）。`wezterm --config-file <repo>\wezterm\wezterm.lua show-keys` で読み込み成功（exit 0）を確認。

### 注意

- 旧ハンドラ（json 比較版）は reload では**解除されない**（#2）。保存での自動 reload 後も点滅が残るなら、旧ハンドラの残骸が原因なので WezTerm の完全再起動が必要。
- 実機での確認は、コピーモードに入って背景が点滅しないこと、選択が黄背景で見えること。

## 26. Codex が起動しない「Remote Control is not connected (errored)」（2026-09-15）

### 症状

`codex` で起動すると、`start-codex.ps1` が `Remote Control is not connected (errored)` を投げて止まる。

### 原因

#22 の 409 競合が再発した。Codex のログ（`~/.codex/logs_2.sqlite`・target `remote_control`）では、**デスクトップ版の内部 app-server（9/11 から起動したまま）が 07:55:53 に Errored → Connected** で登録を取り、08:15 起動の常駐サーバーは `HTTP error: 409 Conflict ... "Remote app server already online"` を 30 秒ごとに繰り返していた。ネットワークは正常（chatgpt.com:443 到達）。9/14 にデスクトップ側を OFF にしたはずだが、起動しっぱなしのデスクトップ版がスリープ明けなどに再接続したとみられる（設定が ON に戻ったのかは未確定）。

`start-codex.ps1` は「connected になるまで最大 30 秒待ち、ダメなら throw」だったため、競合中は **CLI 自体が起動できなくなっていた**。スマホに見えないだけで CLI としては使える状態なのに、止めてしまうのは過剰だった。

### 対処

- `start-codex.ps1`: 共有サーバーが応答していれば、`errored` は 3 秒、それ以外は 30 秒まで待つ。未接続なら**警告を出して `--remote` で起動を続ける**（ローカル専用 CLI には黙って切り替えない方針は維持）。共有サーバー自体が 30 秒応答しない時だけ throw する。PowerShell パーサで構文エラー 0 を確認。
- 根本対処はユーザー操作: デスクトップ版 Codex の Remote Control を OFF にするか、デスクトップ版を完全終了する。常駐サーバーは 30 秒以内に自動再接続し、共有サーバーに乗っている CLI の会話もスマホに出る。デスクトップ版のプロセスは Claude 側から kill しない。

### 追記: 会話が分かれる仕組みと「CLI 軸」の運用（同日 12:03 決着）

- **Remote Control はアカウントで 1 つ。** デスクトップ版の内部 app-server（stdio 専用で、外から `--remote` 接続できない）と常駐サーバーは、同じ installation id（`~/.codex/.codex-global-state.json` の `electron-local-remote-control-installation-id`）で競合する。CLI の会話を、デスクトップ版とスマホの両方でライブ共有する手段は現行仕様に無い（openai/codex #45386 が未対応）。
- **デスクトップ版が Remote Control を持っている間は、CLI の会話がスマホとデスクトップ版に出ても、それは写し。** 08:27:21 にデスクトップ版が各リポジトリの会話を `originator: Codex Desktop` として 11 本作成した（`01a0a23f-…`）。スマホからの入力は、11:58 に写し `01a0a23f-203d…` 側で `thread/resume` され、CLI の元の会話 `01a0a23b…` には入らなかった＝**会話が分岐した**。自動では合流しない。
- **決定（ユーザー）: CLI 軸＝案 C。** デスクトップ版の「設定 → Connections → Control this Mac or PC」を OFF にした。ログでは 12:03:08 にデスクトップ側が `remoteControl/disable` → `Connected→Disabled`、12:03:33 に常駐サーバーが `connected`。以後、スマホは常駐サーバー上の CLI の会話そのものに入力する（同じサーバーの同じ会話なので分岐しない）。
- **運用ルール:** CLI の会話に**デスクトップ版から打たない**（打つとデスクトップ版の写しに入って分岐する）。デスクトップ版は別の作業用。`codex` 起動時に「Remote Control is errored」と警告が出たら、デスクトップ版の上記設定が ON に戻っていないか確認する。
- **実機確認（同日）:** 案 C への切替後、ユーザーがスマホから CLI の会話へ送信し「大丈夫そう」と確認（分岐なし）。
- **訂正（同日・ユーザー実機）:** デスクトップ版では、CLI の会話への入力が**仕様としてできない**（入力欄が無効）。上の「デスクトップ版から打たない」は注意ではなく、アプリ側がすでに防いでいる。分岐が起きうるのは「デスクトップ版が Remote Control を持っている間に、スマホから写しに打つ」経路だけ。案 C ならこの経路も無い。

## 27. Codex から Claude 宛ての受信箱に書けない（Access denied）（2026-09-15）

### 症状

Codex → Claude ブリッジの `Codex/ask-claude.ps1` を Codex から実行すると、`Access to the path 'C:\Users\81809\AppData\Local\codex-claude-bridge\3644\inbox\<id>.json.tmp' is denied.` で失敗する。同じスクリプトを Claude 側のシェルで実行すると成功する。

### 原因

Codex の Windows サンドボックス（`~/.codex/config.toml` の `[windows] sandbox = "elevated"`）は、コマンドを `CodexSandboxUsers` グループのアカウント（`CodexSandboxOnline`/`Offline`）で実行する。書き込めるのは、ワークスペース・`%TEMP%`・`/tmp` 相当だけ（rollout の `turn_context` の `permission_profile` で確認）。`%LOCALAPPDATA%` 直下に作ったフォルダでは、`CodexSandboxUsers` は読み取りのみだった。

### 対処

受信箱を `%LOCALAPPDATA%\Temp\codex-claude-bridge` に移した（`Codex/bridge-common.ps1`）。`Temp` には `CodexSandboxUsers` の Modify が継承付きで付いているので、中に作るフォルダにも書ける。`config.toml` は変更していない。移設後、Codex 本体から Claude へ送って返答を受け取れることを確認した。

### 別件: 実際の設定を正とした（backlog B13 CLOSED）

`~/.codex/config.toml` の実際の値は `sandbox_mode = "workspace-write"`・`approvals_reviewer = "auto_review"`（`approval_policy = "never"` はそのまま）。`Codex/README.md` と #17 の 09-14 更新にある「never + danger-full-access の確認なし実行」と食い違っていた。いつ・何が戻したのかは未確認。

2026-09-15、ユーザーの「どちらでもいい、お互いにやりやすい運用で」を受けて、**実際の `workspace-write` を正とし、`Codex/runtime.toml` と docs を合わせた**。理由は次の 2 つ。

- Codex の実行環境を変えずに済み、ブリッジも今の設定で動作確認済み。
- ブリッジで外から依頼が入るので、書き込み範囲の制限は残す方が安全。

ワークスペース外に書き込む必要がある作業では、Codex は確認を求めずに失敗し、その旨を報告する。

### 教訓

- Codex に実行させるスクリプトの書き込み先は、ワークスペースか `%TEMP%` 配下にする。Claude 側で動いても、Codex のサンドボックスでは拒否されうる。
- Codex の実効権限は `config.toml` ではなく、rollout の `turn_context`（`sandbox_policy`・`permission_profile`）で確認する。

## 28. 自動更新前から開いている Claude セッションが、ブリッジで「待受なし」になる（2026-09-15）

### 症状

B14 の結合テストで、実在する Claude セッションを指す起動記録を置いたのに、`Codex/ask-claude.ps1` が「待受中のセッションなし」と判定した。

### 原因

Claude Code の自動更新は、**動いている実行ファイルを `claude.exe.old.<数字>` に改名**してから新しい `claude.exe` を置く。更新前から開いているセッションのプロセス名は `claude.exe.old.1789433486565` のようになる（実測: 20260915_IG のセッション）。ブリッジは名前が `claude` のプロセスだけを Claude と見なしていたので、次の 2 つが起きていた。

- `ask-claude.ps1`: 待受中でも、送り先の候補から外す。
- `claude-listen.ps1`: 親プロセスをたどっても `claude.exe` が見つからず、待受を起動できない。

### 対処

名前の判定を `claude.exe` と `claude.exe.old.<数字>` の両方に一致させた。PID の使い回しで別のプロセスへ届く心配は、開始時刻の照合で防いでいるので、名前の判定を緩めても安全。

### 教訓

- Windows で実行中のプロセスを実行ファイル名で特定する時は、自動更新による改名を想定する。本人確認には、PID と開始時刻の組を使う。

## 29. Codex ステータスをタブバーへ移設。`wezterm.lua` からのプロセス起動は 0xc0000142 で失敗する（2026-09-16）

### きっかけ

ユーザー指摘「A（Codex 内蔵 status_line 1 行）だとペイン分割した時によめなくね?」。実測で裏付けられた:

| 実測 | 値 |
|---|---|
| 内蔵 status line（3 項目・pane 実測） | `gpt-5.6-sol medium · Context 66% left · 20260916_life-codex` = **63 桁** |
| 制限まで載せた 5 項目版の見積り | 約 **86 桁** |
| その時の Codex ペイン幅 | 94-95 桁（ギリ入る） |
| その時のクロコ側ペイン幅 | **47 桁**（3 項目でも入らない） |

**ペイン内に出す表示は、分割前提の運用と構造的に相性が悪い**。2026-08-20 にクロコ statusline を 4 段化したのと同じ壁。

### 対処: タブバー（`set_right_status`）へ

`set_right_status` はタブバー領域に描かれる＝**ウィンドウ幅で固定**（ここでは 190 桁）。ペインをいくら割っても縮まない。

#### 置き場所は「値の性質」で決める（ユーザー指摘で初版から修正）

初版は cwd と Git もタブバーへ出したが、ユーザー指摘「ディレクトリは各セッションごとに異なるからまとめられるとおかしい」で誤りと判明した。**タブバーはウィンドウに 1 本しかない**ので、ペインごとに違う値を置くと「今どのセッションの cwd を見ているのか」が分からなくなる。正しい分担:

| 値 | 性質 | 置き場所 |
|---|---|---|
| モデル+effort / context 残量 / **cwd** / **branch** | **セッション固有** | **Codex 内蔵 status line**（そのペインの中） |
| **5h / 7d 使用制限** | **アカウント共通**（全セッションで同じ枠） | **タブバー右**（1 つで足り、切れると困る） |

判定基準は「切れると困るか」×「1 つで足りるか」。使用制限だけが両方を満たす。

- `Codex/tabbar-status.ps1`: **1 プロセス**で全 Codex ペインを見て、ペインタイトル `codex | <thread-uuid> | <model>` の UUID から rollout を解決し、**最も新しく書かれた rollout の使用制限**を `%LOCALAPPDATA%\Temp\codex-status\account.json` に 1 つだけ書く（制限はアカウント共通で、セッション間の差は読んだ時刻の古さだけ）。セッション固有の値は一切書かない。ライフサイクルフックは不要。
- `wezterm/wezterm.lua`: `update-status` が `account.json` を読んで `set_right_status`。**アクティブペインが Codex の時だけ**出す（クロコのペインで Codex の制限を出すと紛らわしい。クロコ側の制限は Claude 自身の statusline が持つ）。**分割・移動・幾何修復を一切しない**ので、#19 の配置ずれ機構ごと不要になった。
- Codex 内蔵は `status_line = ["model-with-reasoning", "context-remaining", "thread-name", "project-name", "git-branch"]`（ユーザー指定: セッション名はディレクトリの直前）。実測で 5 項目は約 96 桁＝94 桁ペインを 2 桁あふれ、末尾の `git-branch` から切れる。名前は中ほどなので残る。**`thread-name` は `/rename` するまで出ない**（項目定義が "omitted when unnamed"。実測: 名前付きセッションでは `20260916_life-codex` と表示され、未命名の新規セッションでは項目ごと消える）。`git-branch` も起動直後は出ず、スレッドの活動時に解決される（binary に `StatusLineBranchUpdated` / `SyncThreadGitBranch` あり）。パス全体が要るなら `project-name` → `current-dir`（約 45 桁増えるので広いペイン限定）。`terminal_title` は **触らない**（`session-id` が監視の結合キー）。
- `hide_tab_bar_if_only_one_tab` は一度 false にしたが、**ユーザー判断で true に戻した**（2026-09-16）。1 タブ時はバーごと消えて使用制限も出ないが、通常は 2 タブ（クロコ用 / Codex 用）運用なので実害は稀で、ペイン領域を常時 1 行削られる方を嫌った。1 タブでも出したくなったら false に戻すだけ。

検証（headless）: 3 つの Codex セッションが混線せず、それぞれ別 cwd・別 rollout・別使用率で書き出されることを確認（qgis / Instagram / life-haruto）。`wezterm --config-file <repo>\wezterm\wezterm.lua show-keys` exit 0。

### 🚫 地雷: `wezterm.lua` から監視プロセスを起動してはいけない

自己修復のつもりで `wezterm.background_child_process({ conhost, "--headless", "pwsh.exe", ... })` を `update-status` に入れたところ、**30 秒ごとに `pwsh.exe - アプリケーション エラー: アプリケーションを正しく起動できませんでした (0xc0000142)` のモーダルダイアログ**が出た。

- 証拠: System ログ **イベント ID 26（アプリケーション ポップアップ）** に 11:00:46 / 11:01:15 / 11:02:15 / 11:02:55 / 11:03:15 / 11:03:45 の 6 件（≒30 秒間隔＝スロットル周期と一致）。同時刻帯に `conhost.exe` の Application Error が 10 件。それ以前は 0 件。
- 原因: **0xc0000142 = STATUS_DLL_INIT_FAILED**。`wezterm-gui.exe` はコンソールを持たない GUI プロセスで、その子として `conhost --headless` は初期化できない。タスクスケジューラ経由なら成立する（`Codex Remote Control` が実績）。
- 対処: Lua からの起動を削除し、**ログオンタスク `Codex Tab Bar Status`**（`Codex/register-tabbar-status-task.ps1`）へ移した。Lua は**読むだけ**で、鮮度 30 秒を過ぎたら黙って非表示にする。監視側は WezTerm が落ちても exit せずバックオフして待つ（完全再起動が routine な環境なので daemon にした）。
- 停止確認: 最後のポップアップ 11:03:45 → 監視プロセス起動後、11:05:41 時点で 2 分間ゼロ（発生間隔 30 秒に対し十分）。

### 🚫 地雷 2: ログオンタスクの監視は `WEZTERM_UNIX_SOCKET` を継承しない

タスク配下へ移した直後、監視プロセスは生きているのに heartbeat が進まなくなった（＝表示が永久に空）。

- 原因: `WEZTERM_UNIX_SOCKET` は **wezterm-gui の子プロセスにだけ**渡る。タスクから起動した監視には無く、`wezterm cli list` が `failed to connect to Socket("gui-sock-10064")` で **exit 1**。実測: 同じコマンドを env 明示ありで exit 0 / 無しで exit 1。
- 対処: 監視が自分でソケットを探す。`%USERPROFILE%\.local\share\wezterm\gui-sock-<pid>` のうち **`<pid>` が生きている `wezterm-gui`** のものだけを採用し（死んだ GUI のファイルが残る）、複数 GUI がある場合は全ソケットの `wezterm cli list` をマージする。`wezterm.exe` も PATH 頼みにせず `Get-Command` で解決し、無ければ `%ProgramFiles%\WezTerm\wezterm.exe`。
- 併せて: **失敗時も heartbeat は進める**（「デーモンが生きている」と「WezTerm が起動している」は別の事実）。片方の失敗で両方が止まると、一時的な失敗と監視の死が区別できず、今回のように原因究明が遅れる。5 回連続で見つからない時だけ `errors.log` に 1 行残す。

**教訓**: `automatically_reload_config = true` は**編集した瞬間に本番へ出る**。GUI プロセスからの子プロセス起動は、まず 1 回だけ手で叩いて成否を見てから常駐ループに入れる。モーダルダイアログを出す失敗はリトライさせてはいけない。

### 注意: 反映には WezTerm の完全再起動が要る

`wezterm.on()` の登録は reload で解除されない（#2）。旧 `update-status`（ペインを分割する版）と、上記の失敗した conhost 版が、**プロセスが生きている間は登録されたまま**。したがって:

- 旧 4 段ステータスペインは、完全再起動するまで作られ続ける（手で閉じても復活しうる）。
- 完全再起動後に初めて「タブバーのみ」の状態になる。

### 2026-10-01 実機確認と後始末（backlog B16・B17 CLOSED）

- 9/28 の完全再起動の後、古い 4 段ペインは作られず、0xc0000142 のダイアログも 0 件（System ログ ID 26）。使用制限・透け具合・セッション名も本人が確認した。
- **見落としていた点**: `Ctrl+Shift+N` の Codex は新しいウィンドウ＝タブ 1 つなので、`hide_tab_bar_if_only_one_tab = true` でタブバーごと消え、使用制限が見える場面がほぼ無かった（9/16 の「通常は 2 タブ運用」という前提が、今の使い方と合っていなかった）。Codex のペインがあるウィンドウだけ、`update-status` の override で 1 タブでもバーを出すようにした（`window_has_codex`）。override の状態キーは `override_state_<id>` に変えた。reload では旧ハンドラが残る（#2）ので、同じキーを共有すると新旧で奪い合い、override を張り直し続けて点滅する（#25 と同じ形）。
- 内蔵の `git-branch` は、最初のやりとりの後でも出なかった（0.154.0）。上の「スレッドの活動時に解決される」は、少なくとも常駐サーバー経由の今の構成では当てはまらない。backlog W7。
- 旧方式のファイル（`session-status.ps1`・`install-session-status.ps1`・`hooks.json`・`test-session-status.py`・`statusline.ps1`）は削除した。#18〜#20 に出てくるこれらのファイルは、git の履歴にだけ残っている。

## 30. Claude Code のペインでコピーできない・選択の塗りつぶしが消えて点滅する（2026-09-29）

### 症状

作業中の Claude Code のペインで、`Ctrl+Shift+X`（コピーモード）で選択すると、塗りつぶしが消えたり点滅したりして、`y`/`Enter` でうまくコピーできない。マウスのドラッグ選択も、離す前に消えることがある。

### 原因（WezTerm 本体のバグ。設定では直せない）

WezTerm のソース（インストール済みの `20260117-154428-05343b38` と同じコミット）で確定した。

- **コピーモード**: `wezterm-gui/src/overlay/copy.rs` の `get_lines` / `with_lines_mut` が、描画のたびに `delegate.get_current_seqno() > last_result_seqno`（＝そのペインに前回から出力があったか）を見て `update_search()` を呼ぶ。`update_search()` は検索語が空なら `clear_selection()` で**選択を消す**。検索語があれば選択を最初の一致へ**差し替える**。選択の起点（`start`）は残るので、カーソルを動かすと選択が作り直され、次の出力でまた消える。これが点滅の正体。`y` を押した瞬間に選択が空なら、何もコピーされない。
- **マウス選択**: `termwindow/mod.rs` の `check_for_dirty_lines_and_invalidate_selection` が、選択範囲の行が 1 行でも書き換わると選択を消す（文字が同じでも、書き直されれば消える）。

作業中の Claude Code は、スピナーと経過時間を毎秒書き換える（実測: 0.9 秒の間隔で 2 回取った画面のうち、変わったのはスピナー行と進捗行の 2 行だけ）。数行の書き換えでも「そのペインに出力があった」ことになり、コピーモードの選択は毎回消える。

- **判定はペイン単位**。別のペインで Claude が動いていても、コピー元のペインに出力がなければ影響しない。
- 待機中の（スピナーが止まった）ペインでは、基本的にそのままコピーできる。
- 上流: [wezterm/wezterm#7984](https://github.com/wezterm/wezterm/issues/7984)（2026-07-27 起票・open。最小再現つきで症状が一致）。修正案 [#8037](https://github.com/wezterm/wezterm/pull/8037) は未マージ。先行の #7761 はマージされずに閉じられた。2026-09-29 時点の `main` の `copy.rs` も同じロジック＝**nightly に更新しても直らない**。
- 2026-09-15 の #25（背景の点滅）とは別件。#25 は `update-status` の `set_config_overrides` 連打が原因で、修正済み。WezTerm は 2026-09-28 08:00 に完全再起動済みなので、旧ハンドラの残骸（#2）も今回の原因ではない。

### 回避策

| 何をコピーしたいか | 方法 |
|---|---|
| Claude の直前の返答 | Claude に **`/copy`**（`/copy N` で N 個前の返答）。狭いペインでも折り返しの改行が入らない全文が取れるので、これが最良 |
| 画面・スクロールバックの任意の部分 | **`Ctrl+Shift+Y`**（2026-09-29 追加）。ペインのスクロールバック全体を `%LOCALAPPDATA%\Temp\wezterm-pane-<id>.txt` に書き出し、新しいタブの nvim（`-R` 読み取り専用・最終行から）で開く。写しは書き換わらないので、nvim の `V`+矢印+`y` でも、そのタブでの `Ctrl+Shift+X` でもコピーできる。`:q` でタブごと閉じる |
| 待機中のペイン | 従来どおり `Ctrl+Shift+X`（IME OFF） |

`Ctrl+Shift+Y` は Lua の `io.open` で書き出すだけで、子プロセスは起こさない（#29 のルールを守っている）。書き出し先は Temp 直下なので `mkdir` も要らない。`get_logical_lines_as_text` を使うので、端末の自動折り返しは 1 行に戻る（Claude 自身が入れた改行は残る）。

### ステータス

- 2026-09-29: 原因をソースで確定し、上流 #7984 と照合。`Ctrl+Shift+Y` を追加し、`wezterm --config-file … show-keys` で読込成功（exit 0）と `CTRL Y -> EmitEvent(user-defined-6)` の登録を確認。GUI での動作確認は backlog **B18**。上流の修正は **W6** で見張る（#8037 がマージされたら、コピーモードを直接使えるようになる）。
- 2026-09-29 実機確認（B18 CLOSED）: ユーザーが `Ctrl+Shift+Y` で開いた nvim から「問題なくコピーできた」と確認。**稼働中の Claude セッションを再起動しても、コピーモードの点滅は直らない**（原因は Claude ではなく、出力を受けた時の WezTerm の処理。新しいセッションでも、スピナーが回っていれば同じ）。

### 教訓

- 「選択が消える・点滅する」は、まず**そのペインが出力し続けていないか**を見る。`wezterm cli get-text` の画面を少し間を空けて 2 回取り、差分の行を見れば分かる。
- 設定を疑う前に、WezTerm の版と同じコミットのソースを読む。今回は `overlay/copy.rs` の `update_search()` を読んで決着した。

## 31. Gemini CLI が `IneligibleTierError` で起動しない → 個人向けは終了。後継は Antigravity CLI（`agy`）（2026-10-05）

### 症状

`gemini -p "..."` が起動時に止まる（gemini-cli 0.38.1・npm のグローバル導入・個人の Google アカウントでログイン）。

```
IneligibleTierError: This client is no longer supported for Gemini Code Assist for individuals.
To continue using Gemini, please migrate to the Antigravity suite of products: https://antigravity.google
```

### 原因（壊れたのではなく、提供の終了）

Google が 2026-05-19 に告知し、**2026-06-18 に、個人向け（無料・Google AI Pro・Ultra）の Gemini CLI への応答を止めた**（[公式ブログ](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)）。今も使えるのは、有料の Gemini API キーと、企業向けの契約（Code Assist Standard／Enterprise）だけ。

- **入れ直し・最新版（0.62.0）への更新・設定の削除・別の個人アカウントでのログインでは戻らない**。個人向けは全員が同じ日に止まった。
- 有料の API キーにすれば Gemini CLI のまま使えるが、従量課金になる（本人の判断が要る）。

### 対処: Antigravity CLI（`agy`）へ移る

| 道 | 費用 | 判定 |
|---|---|---|
| **Antigravity CLI（`agy`）** | 無料の個人アカウントでも使える（週ごとに戻る枠・週の上限あり。[Plans](https://antigravity.google/docs/plans/)） | ◎ 採用 |
| Gemini CLI ＋ 有料の API キー | 従量課金 | △ 課金の判断が要る |
| Gemini CLI のまま入れ直す | — | × 個人向けは終了済み |

入れ方（[公式の手順](https://antigravity.google/docs/cli/install/)）:

```powershell
irm https://antigravity.google/cli/install.ps1 | iex
```

- インストーラは、本体を公式サーバーから落とし、**SHA512 で照合してから** `%LOCALAPPDATA%\agy\bin\agy.exe` に置き、`agy install` で環境を整える（2026-10-05 に中身を読んで確認）。管理者は要らない。以後は**自分で裏で更新する**。
- 最初の 1 回は、対話の `agy` でログインする（ブラウザで Google アカウント）。鍵は Windows 資格情報マネージャーに入る。初回の起動で、Gemini CLI の設定を移すかの一覧が出る。
- 頭出しなしの実行（`gemini -p` の代わり）は **`agy -p "..."`**（`--print`）。出力は `--output-format text|json|stream-json`。**ログイン済みの資格情報を使う**ので、先に対話で 1 回ログインしておく（していないと `authentication required` で終わる）。確認が要る道具は既定で黙って断られ、exit 0 のまま stderr に出る（[headless](https://antigravity.google/docs/cli/headless/)）。
- 設定は `~/.gemini/antigravity-cli/settings.json`。`~/.gemini/GEMINI.md`（全体の決まり）はそのまま読まれる。MCP は `~/.gemini/config/mcp_config.json`。スキルは `~/.gemini/antigravity-cli/skills/`（[移行の手順](https://antigravity.google/docs/cli/gcli-migration/)）。
- ⚠️ Claude Code の自動モードは、`irm … | iex` もダウンロード済みのインストーラの実行も「外から取ってきたコードの実行」として止める（2026-10-05 実測）。**インストールは本人が自分のターミナルで行う**。

### ステータス

- 2026-10-05: 原因を公式で確認し、`agy` へ移ると決めた（backlog **B21**）。インストーラは読んで確認済み。インストールとログインは本人の作業待ち。画像を見せる相談（ほかのリポのセッションの用途）が `agy -p` でできるかは、ログイン後に確かめる。
- 2026-10-05（同日・解決・B21 CLOSED）: 本人が Claude Code の `!` でインストーラを実行 → `agy` 1.2.16。出力の `ERROR: logging before google.Init: I…` は Google の記録の決まり文句で、行頭が `I`（お知らせ）なので無害。ユーザーの PATH にも足されるが、**開いていたシェルには届かない**＝新しいターミナルで `agy` → ブラウザで Google にログイン → **ブラウザに出たコードを `agy` のターミナルへ貼る**。確認: `agy -p "…"` が 11.6 秒で返答（Gemini 3.8 Flash・`~/.gemini/GEMINI.md` の日本語の決まりが効く）。**画像はプロンプトに `@bot-icon.png` と書けば読む**（色と形の説明が実物と一致）。古い `@google/gemini-cli` は本人の了解で npm から削除。`~/.gemini/` は `agy` も使うので残した。

### 教訓

- CLI が「この客は対象外」系のエラーで止まったら、入れ直す前に**提供元の告知**を探す。今回はエラー文が移行先の URL まで示していた。

## 32. Windows Update の再起動で、開いていた Claude のセッションが全部閉じる → 設定 2 か所＋`restore`（2026-10-14）

### 症状

- 使用時間（アクティブ時間・6〜22 時）の中なのに、更新が入って 15 分ほどで再起動される（9/23 は 12:50 に入って 13:05、10/14 は 12:19 に入って 12:33）。
- 再起動の後、開いていた 9 つのセッションを、1 つずつ cd して `claude --resume` し直すのに 10 分かかった。
- 手で戻した時に、同じ会話を 2 つのペインで開いていた（同じ会話 ID のプロセスが 2 つ）。1 つの会話に 2 つが書き込むと、あとで再開した時に片方のやりとりが見えなくなることがある。
- 夜に再起動されると（9/01 1:32・9/10 1:46）、次にサインインするまで（6:33・7:41）、夜の自動タスクと Slack の受け口が止まっていた。

### 原因（実測）

| 見た所 | 値 | 意味 |
|---|---|---|
| `HKLM\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings` の `IsExpedited` | `1` | 設定 → Windows Update → 詳細オプションの「最新の状態にしてください」がオン（26H2 の本人の画面の名前。説明は「…できるだけ早く最新の状態に保ってください。作業内容を保存するための 15 分間のリマインダーを受け取ります。」）。再起動の 15 分前に知らせて、使用時間を無視する。上の 15 分の間隔と一致 |
| 同じ所の `IsContinuousInnovationOptedIn` | `1` | 「利用可能になったらすぐに最新の更新プログラムを入手する」がオン。入れなくてよいプレビュー更新まで自動で入る。7/29・8/28・9/23 のプレビュー更新が、それぞれ再起動を連れてきた（直近 3 か月の更新による再起動 7 回のうち 3 回） |
| 常駐タスクの `Principal.LogonType` | 全部 `Interactive` | サインインしている間しか動かない。更新後の自動サインインも効いていない（9/10 1:46 の再起動の後、最初のサインインは 7:41） |
| `~/.claude/sessions/<pid>.json` | 再起動の前の物が 1 つも残っていない | Claude は終わる時にこれを消す。何が開いていたかを後から知る手段が無かった |

確かめ方: 再起動は System ログの ID 1074（`MoUsoCoreWorker.exe`・`TrustedInstaller.exe`・`MoNotificationUx.exe`）、入った更新は `(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher().QueryHistory(0, 80)`、サインインは System ログの Winlogon ID 7001。

### 対処 1: Windows の設定（本人がする・管理者不要）

| 設定 | 推奨 | 確かめ（上のレジストリ） | 戻し方 |
|---|---|---|---|
| 詳細オプション →「最新の状態にしてください」 | **オフ**（2026-10-14 本人がオフ＝`IsExpedited` 0 を確認） | `IsExpedited` = 0 | オンに戻す |
| 「利用可能になったらすぐに最新の更新プログラムを入手する」（説明「セキュリティ以外の最新の更新プログラム、修正、機能強化がロールアウトされたら、いち早く入手しましょう。」） | どちらでもよい。**今はオンのまま**（本人 10/14「このままでもよくて」） | `IsContinuousInnovationOptedIn` | — |

- **どちらの項目も、セキュリティ更新には効かない**。前者は「いつ再起動するか」（すぐ → 使用時間の外か自分で選んだ時刻）、後者は「セキュリティ以外の」プレビュー更新を入れるかだけ。毎月のセキュリティ更新と緊急の更新は、どちらの設定でも自動で入る。前者をオフにした分、昼に入った更新が効くのは次の再起動（夜か自分で再起動した時）まで遅れる。急ぎの脆弱性の報道を見たら、自分で再起動して `restore` すればよい。
- **「アプリの再起動」では WezTerm と Claude は戻らない**。この機能は、アプリが Windows に「再起動したら開き直して」と届け出ている（`RegisterApplicationRestart`）時だけ効く。`wezterm-gui.exe` と `claude.exe` の中にこの名前は無かった（2026-10-14 実測）。ブラウザなど届け出ているアプリには効く。WezTerm の中の会話は `restore` で戻す。
- 項目の名前は版で変わる。26H2 の文言は `C:\Windows\System32\ja-JP\MusUpdateHandlers1.dll.mui`（UTF-16）にある。2026-10-14、Claude が最初に伝えた名前（「最新の状態にする」）では本人が見つけられなかった。
- 画面で見つからない時は、レジストリへ直接書けば同じになる（このキーは管理者でなくても書ける＝`BUILTIN\Users` に SetValue）: `Set-ItemProperty 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings' -Name IsExpedited -Value 0` と、同じく `-Name IsContinuousInnovationOptedIn -Value 0`。戻すなら `-Value 1`。
| アクティブ時間 | 6〜22 時のまま | `ActiveHoursStart`／`ActiveHoursEnd` | — |
| アカウント → サインイン オプション →「アプリの再起動」（再起動できるアプリを保存し、サインインした時に開き直す） | 本人が 10/14 にオン | `HKCU\Software\Microsoft\Windows NT\CurrentVersion\Winlogon` の `RestartApps` = 1 | オフに戻す |
| アカウント → サインイン オプション →「更新後にサインイン情報を使って自動でセットアップを完了する」系の項目 | 本人が決める | — | オフに戻す |

- 最初の 2 つで、昼間の再起動とプレビュー更新の再起動が無くなる。セキュリティ更新は変わらない（新機能が数週間遅れるだけ）。
- アクティブ時間は最長 18 時間なので、夜の自動タスク（2〜3 時台）と朝の作業の両方は守れない。動かさない。
- 自動サインインをオンにすると、夜に再起動されても自動でサインインし（画面はロックのまま）、常駐タスクが動く。代わりに、更新で再起動した時だけはパスワードなしでサインイン済みの状態になる。
- それでもセキュリティ更新の再起動は月 1 回ほど残る。なので対処 2 が本命。

### 対処 2: 再起動されても `restore` 1 回で戻す（このリポ）

| 物 | 中身 |
|---|---|
| `claude/session-snapshot.ps1`（ログオンタスク `Claude Session Snapshot`。登録は `claude/register-session-snapshot-task.ps1`） | 2 分おきに、生きている対話セッション（`kind` が `interactive`・PID とプロセスの開始時刻 `procStart` が一致）の会話 ID・フォルダ・名前を `~/.claude/state/open-sessions.json` に書く。起動して最初の 1 回だけ、前の控えのプロセスが 1 つも生きていなければ `open-sessions.prev.json` へ移す。`session-history.json` にはフォルダごと・呼び名ごとの最後の対話セッション |
| `restore`（`claude/restore-sessions.ps1`） | prev を一覧にして、Enter で全部 `claude --resume <会話 ID>` で開き直す。1 タブを 2×2 に割って 4 つずつ（`-Tabs` で 1 つ 1 タブ・`-PerTab 2` で左右）。外したい番号を打ってから Enter・`q` でやめる。`-Skip`・`-Again`・`-DryRun`。**続きを頼む**: 一覧で `c` も打つか `restore -Continue` で、再起動の直前の写しで作業中（`status` が `idle` 以外）だった会話（一覧の ●）にだけ、最初に「再起動で止まった。状態を確かめて続きを。終わっていたら一言」と送る（`claude --resume <ID> '<一言>'`）。待機中だった会話には送らない（要らない作業を始めるため）。既定はオフ（本人 10/14） |
| 知らせ（`powershell/profile.ps1`） | 再起動の後に開いた PowerShell に「↺ 再起動の前に開いていた Claude の会話が N 個 → restore」と 1 行。`restore` か `restore -Skip` をするか、3 日たつと消える |
| `cc [リポ]`／`cn [リポ] [名前]`（`powershell/profile.ps1`） | `cc`＝前回の続き（`session-history.json` のそのフォルダの最後の対話セッションを `--resume`）。`cn`＝新しく（`--name yyyyMMdd_<名前>`。名前を省くと [リポ] に打った字）。[リポ] はフォルダ名の一部か、会話の名前の日付を外した部分（`20261005_life` → `life`）。省くと今のフォルダ。リポの一覧は持たない（公開リポ） |

守っていること:

- **閉じた会話は、2 回続けて見えなかった時に初めて控えから外す**。シャットダウンの途中（Claude が先に閉じられ、控えの道具がまだ動いている数秒）に写しを取っても、控えが空にならない。
- **空の控えで prev を上書きしない**（再起動が 2 回続いても消えない）。prev へ移すのは控えの道具の起動の最初の 1 回だけで、タスクを登録し直しただけでは移さない。
- **同じ会話が開いていれば、`cc` も `restore` も開かない**（上の二重起動の事故を防ぐ）。
- **`cc` は `claude --continue` に頼らない**。夜の自動タスクの `claude -p` も同じフォルダに会話の記録を残す（実測: 2〜3 時に `entrypoint` が `sdk-cli` の記録が 4 本）ので、`--continue` がそちらを拾うおそれがある。控えに無いフォルダの時だけ `--continue` にし、そのフォルダで今セッションが開いていれば開かない。
- 読むのは `~/.claude/sessions/<pid>.json` の会話 ID・フォルダ・名前・開始時刻だけ。隣の `.key`（セッション間の通信の鍵）には触らない。控えは `~/.claude/state/`（PC の中だけ・git の外）。
- `wezterm.lua` からは何も起動しない（#29）。ペインを開くのは、本人が WezTerm の中で打った `restore` が呼ぶ `wezterm cli spawn`／`split-pane`。

直したら: `pwsh -File claude/register-session-snapshot-task.ps1` で登録し直す。**`Stop-ScheduledTask` は conhost だけを止め、中の pwsh は残る**（2026-10-14 実測）。残った古い版が印（Mutex）を持ったままだと新しい版はすぐ終わり、古い版が書き続ける。登録の道具は、古い版の pwsh を止めてから起動する。

外し方: `Unregister-ScheduledTask -TaskName 'Claude Session Snapshot' -Confirm:$false`。外しても `cc`／`cn` は動く（控えが無いフォルダの扱いになる）。

### ステータス

- 2026-10-14: 原因を実測し、道具を作った。画面を出さずに確かめた: 控え 8 件（同じ会話の 2 つのプロセスは 1 件に）・前の起動の控えを prev へ移す・空の控えで prev を上書きしない・閉じた会話は 1 回目は残し 2 回目で外す・`restore` の段取り（6 つ → 4＋2 の 2 タブ、もう開いている物とフォルダの無い物は飛ばす、番号で外す・誤った番号・`q`・`-Skip`）・`cc`／`cn` の行き先（呼び名・フォルダ名の頭・あいまい・無し・開いている会話は開かない）。タスクを登録して `Running`、本物の控えが書かれた。Windows の設定は本人の作業待ち。`restore` で実際にペインが開くかは、平日の 16:30 以降に確かめる（backlog **B22**）。

### 教訓

- 使用時間を守らない再起動は、まず `IsExpedited` を見る。
- 「再起動の前に何が開いていたか」は、終わる時に消える記録からは分からない。生きている間に控えを取る。
- 起動を自動にする時に `--continue` に頼るなら、同じフォルダに `claude -p` の会話が残っていないかを先に見る。

## 33. ローカル LLM が毎秒 1〜2 トークンしか出ず、PC 全体のメモリが詰まる → VRAM に全部載るモデルだけ・`-cram 0`（2026-10-14）

### 症状

- llama-server（Qwen3.5-4B Q4_K_M・`-c 32768`）で、短い問いに 3 分かかった（書き出し毎秒 1.75 トークン・読み込み毎秒 140）。同じモデルの `llama-bench`（全部 GPU・文脈は短い）は書き出し毎秒 32・読み込み毎秒 860。
- 読み込みに 1 分 51 秒かかった。その間、そのプロセスの Private が 4.1GB、PC 全体のコミットが 34.5GB／38.7GB まで上がった（別のセッションが読むだけで測った）。

### 原因（実測）

- **VRAM に載り切らず、一部の層が CPU に回った**。`--fit`（既定でオン）は、空いている VRAM から 1GiB を残す所まで層を減らす。空きは約 3.0GB（画面と常駐のアプリで約 1.0〜1.2GB を使っている）、モデル 2.54GiB＋文脈 32K の KV で入らず、32 層中 24〜27 層だけが GPU に載った（`llama-fit-params -m <gguf> -c 32768` で分かる）。
- CPU に回った層は RAM から読む。この PC は RAM の空きが 2GB ほどしか無く、ページファイルとの出し入れになって 20 倍遅くなった。
- さらに llama-server の既定では、プロンプトの控えを RAM に最大 8GiB 溜める（`--cache-ram`）。

### 対処

- **VRAM に全部載るモデルと文脈の長さだけを使う**。`llama-fit-params -m <gguf> -c <文脈> -fa on -ctk q8_0 -ctv q8_0 -fitt 256` が `-ngl -1`（全部）を返す物だけ。今は Qwen3.5-2B Q8_0（約 2.3GB）を既定にした（`llm/README.md`「モデルの選び方」）。
- `-ngl all` で起動し、VRAM が足りなければ起動しない（`llm/llm.py` が `nvidia-smi` の空きを見て終了コード 3）。
- `-cram 0`（プロンプトの控えを RAM に溜めない）・`-ub 256`（作業用の領域を小さく）・KV を q8_0。
- 使い終わったら止める（`--sleep-idle-seconds 300` で眠ったら、見張り役がプロセスごと終わらせる。眠ったままでも 0.44GB 残るため）。

### 見分け方

- `llama-server` の Private（タスク マネージャーの「コミット サイズ」）が大きいだけなら、慌てなくてよい。Windows は GPU に置いた分もプロセスのコミットとして数える（全部 GPU の Qwen3.5-2B で Private 3.0GB・そのうち llama.cpp が RAM 側に持つのは 0.5GB の mmap だけ）。物理メモリを本当に食うのは、遅い時（＝CPU に回っている時）。
- 遅い時は `-lv 4` で起動し、`load_tensors: offloaded N/M layers to GPU` の N と M が同じかを見る。

### ステータス

- 2026-10-14: 上の対処で `llm/llm.py` を作り、Qwen3.5-2B で書き出し毎秒 30〜34・読み込み毎秒 700〜1870。止まっている時は 0、使っている間は Private 約 3.0GB（多くは GPU の分）。

### 教訓

- 小さい GPU でローカル LLM を選ぶ時は、賢さより先に「全部 GPU に載るか」を `llama-fit-params` で見る。RAM が足りない PC では、一部を CPU に回すと遅いだけでなく PC 全体を詰まらせる。
- llama-server の既定のキャッシュ（`--cache-ram` 8GiB）は、RAM の少ない PC では切る。

## 34. メモリ不足: MCP サーバーが全リポで全部起動していた → 使うリポだけに／常駐のデスクトップアプリを止めた（2026-10-14）

### 症状（別のセッションが 10/14 22 時に測った）

- メモリ 16GB に対してコミット 27〜29GB。Claude Code のセッション 9 個に、MCP サーバーの node・python が約 70 個・約 4.5GB ぶら下がっていた。
- ChatGPT（中身は OpenAI.Codex のパッケージのデスクトップアプリ・実行ファイル名は `ChatGPT.exe`）が 14 プロセス・約 1.6GB。

### 原因

- MCP サーバー 8 個を `~/.claude.json` の全リポ共通（ユーザー全体・`mcpServers`）に置いていた。全リポ共通の物は、どのリポのセッションでも（Slack の受け口や夜のタスクの `claude -p` でも）全部起動する。各リポの `disabledMcpServers` で一部を止めていたのは 3 リポだけだった。
- デスクトップアプリはパッケージのスタートアップ タスク（表示名「ChatGPT」・`TaskId="App"`）が有効で、サインインのたびに起動していた。紛らわしいが、古い方のパッケージ OpenAI.ChatGPT-Desktop（表示名「ChatGPT Classic」）は自動起動が元から無効で、動いていなかった。

### 対処（本人 10/14「1やる　2とめる」）

| 何を | どうした | 戻し方 |
|---|---|---|
| MCP の置き場 | `claude/mcp_scope.py --apply` で、全リポ共通から外し、使うリポの登録（`projects[<パス>].mcpServers`＝`claude mcp add -s local` と同じ所）へ移した。どのサーバーをどのリポに置くかは、各リポのセッションに取ったアンケートの答えと、過去 30 日の会話の記録で呼んだ回数で決め、計画は `~/.claude/state/mcp-plan.json`（リポの名前が入るので公開リポに置かない）。使っていない物は消さず、持ち主のリポに「止めた状態」（`disabledMcpServers`）で置いた | `python claude/mcp_scope.py --revert`（移した記録 `~/.claude/state/mcp-scope-applied.json` を見て全リポ共通に戻す。前から止めてあった印は残す）。当てる前の `~/.claude.json` は、`--apply` が同じ所に `.claude.json.bak-mcpscope-<日付>` として控える |
| あるリポで MCP が要る | そのリポで `/mcp` から入れる（止めた状態で置いた物）か、計画に足して `--apply` | — |
| 別のリポにもう置いてある物を、もう1つのリポに足す | 全リポ共通に無いので `--apply` は使えない。持ち主のリポの定義を、足すリポの `projects[<パス>].mcpServers` へそのまま写す小さなスクリプトを本人が `!` で回し、計画の `enable` にも1行足す（2026-11-08・LINE を読む道具を私用のリポ1つへ） | そのリポで `/mcp` から止めるか、`~/.claude.json` の `projects[<パス>].mcpServers` からその名前を消して、計画の行も消す。書く前の `~/.claude.json` は同じ所に `.claude.json.bak.addline.<日時>` として控えてある |
| あるリポだけ claude.ai の接続を止める | 2026-12-14 の `/doctor` で、仕事のリポ 1 つの `disabledMcpServers`（`~/.claude.json` のそのリポの欄）に claude.ai の接続 4 つ（Notion・Claude Docs・Google Drive・Google Sheets）を足した。ほかのリポは変わらない | そのリポで `/mcp` から入れ直すか、同じ欄からその 4 つを消す。足した名前の記録は `~/.claude/state/doctor-mcp-disabled-20261214.json`、変える前の控えは `~/.claude.json.bak-doctor-20261214` |
| デスクトップアプリ | 起動していた物を終わらせ、設定 → アプリ → スタートアップ の「ChatGPT」をオフ（本人） | スタートアップをオンに戻し、スタート メニューから開く |

- 当てるのは `~/.claude.json`（Claude Code 自身の設定）を書き換えるので、Claude の自動モードは止める（Self-Modification）。本人がプロンプトで `! python claude/mcp_scope.py --apply` と打つ。
- スタートアップ タスクの状態は `HKCU\Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\SystemAppData\<パッケージ ファミリー名>\App` の `State`（2＝有効・1＝ユーザーが無効）。Claude が書こうとすると自動モードが止める（Unauthorized Persistence）ので、設定の画面で本人が切る。
- 効くのは、変えた後に起動したセッションから。開いているセッションは開き直すまで前の MCP を持ったまま。
- 夜のタスクと受け口（`claude -p`）は local の MCP に頼っていない（`--disallowedTools` で止める側の指定だけ）＝外しても壊れない（10/14 確認）。
- 会話の記録で MCP を呼んだ回数を数える時は、ファイルの更新日でなく呼んだ日を見る（開いたままの会話の記録は更新日が今日になる。10/14 にこれで「10/14 まで使っている」と読み違えかけた）。

### ステータス

- 2026-10-14: 道具と計画を作り、`~/.claude.json` の写しで「移す → 戻す」が元どおりになるのを確かめた。デスクトップアプリは終わらせた。
- 2026-10-15 04 時: 本人が `! python claude/mcp_scope.py --apply` と打った（スマホからだと `!` が命令にならず文として届く＝本人の指示として Claude が実行）。8 個を 19 件のキーへ移し、全リポ共通は空。`claude mcp list` で、setup は claude.ai のコネクタだけ・YouTube のリポは google-photos だけ・人生管理のリポは止めた 3 つだけ、を確かめた。各リポの受信箱に知らせた（本人の決定＝確かめ直し不要と添えた）。同日 本人がスタートアップの「ChatGPT」をオフ（`State` 1 を確認）。
- 2026-10-19: 4 日たっても全リポ共通は空のまま（開いているセッションが `~/.claude.json` を書き戻さない）＝当てる前の控え（鍵の写しが入る）を消した（`--revert` は記録から戻すので要らない）。人生管理の非公開リポの控えの道具がリポごとの登録も控えるようになった（受信箱 LIFE-013）ので控えを回し、私用のリポの登録と、Codex の常駐タスクの `Enabled=false` が入ったのを確かめた。
- 2026-10-19 の実測: 付け替えの後に起動したセッションは MCP が 0（計画どおり）。ただし**付け替えの前（10/14）に起動した 9 個のセッションが前の 8 個を持ったまま＝MCP だけで 6.9GB**（1 個で 2.9GB の物も）。空けるには各ペインで `/exit` → `cc`（同じ会話をそのまま開き直す）。
- 2026-10-19 昼: 本人が開き直した（9 個のうち 7 個・1 個は閉じたまま・YouTube のリポの 1 個だけ前のまま）。コミット 30.0GB → 24.2GB・空きの RAM 3.5GB → 4.5GB。開き直したセッションは本体も 0.9〜1.5GB → 0.6〜0.8GB に戻った。MCP を使い続けるリポも、使わない物が外れて 1 個 0.5GB → 0.1GB。
- 人生管理の非公開リポの控えの道具は全リポ共通の `mcpServers` しか控えないので、リポごとの登録も控えるよう、そのリポの受信箱へ頼んだ。

### 教訓

- MCP は「全リポ共通に置いて、要らないリポで止める」ではなく「使うリポにだけ置く」。新しいフォルダ・受け口・夜のタスクのセッションまで全部起動する。
- タスク マネージャーの名前だけでアプリを決めない。実行ファイルのパス（どのパッケージか）を見る。

## 35. Slack の受け口が、切れたのに気づかず黙って止まり、メンションを落とした → 見張りと拾い直し（2026-10-15）

### 症状

- 2026-10-14 17:49:40 につなぎ直した後、19:37:35 に `ConnectionAbortedError` が出るまで 1 時間 48 分、記録に何も出ず、19:08 の本人のメンションを受けなかった（別のセッションが 22 時に拾って処理した・受信箱 SETUP-003）。

### 原因

- `listen.py` が受け取りを無期限に待っていた（`ws.settimeout(None)` のまま `recv()`）。回線が音もなく死ぬと（PC の休止・回線の切り替えなど）、OS がエラーにするまで `recv()` が戻らない。こちらから ping も送っていなかった。
- 切れていた間に来たメンションを、つなぎ直した後に読み直す仕組みが無かった。

### 対処

- 25 秒ごとに ping・70 秒何も届かなければつなぎ直す。合図なしに切れた時と 30 秒より長い途切れの後は、対応表のチャンネルの履歴から拾い直す（12 時間まで・だれかが受けた物は飛ばす）。詳しくは `slack/README.md`「切れたのに気づかない事故を防ぐ」。
- 黙る偽の Slack を手元に立てて、切れたとみなしてつなぎ直し、拾い直しを呼ぶことを確かめた。本番の 2 つの受け口を入れ替えた。
- 拾い直しには投稿役の権限 `channels:history`・`groups:history` が要る。仕事用は持っていて、直近 18 時間の取りこぼしは 0 件（`--catch-up-dry 18`）。いつものワークスペースも 2026-10-19 に本人が足して入れ直し、0 件で読めた（B24 CLOSED）。

### 教訓

- つなぎっぱなしの受け口は、受け取りを無期限に待たない。こちらから ping を送り、返事が無ければ自分で切る。
- 「切れた」と「切れていた間の物」は別の問題。つなぎ直すだけでは、その間の物は戻らない。

## 36. あるリポだけ起動時にオートモードにならない → リポの settings.local.json の defaultMode が上書きしていた（2026-10-31）

### 症状

- 本人「セッション起動時にオートモードにならない」（Instagram-project-v2）。

### 原因

- 全体の `~/.claude/settings.json` は `permissions.defaultMode: "auto"` なのに、そのリポの `.claude/settings.local.json` に `"defaultMode": "bypassPermissions"` が残っていた。設定は 全体 → リポ → local の順に読まれ、後の物が勝つ。

### 対処

- local の `defaultMode` の1行を消した（allow の列などは残した）＝全体の `auto` が効く。ほかのリポの `.claude/settings*.json` に `defaultMode` は無かった（2026-10-31 に grep）。
- 戻し方＝そのリポの `.claude/settings.local.json` の `permissions` に `"defaultMode": "bypassPermissions",` を足し直す。

### 教訓

- 全体の既定を変えても、リポの local に古い `defaultMode` があると効かない。既定のモードを変えたら `*/.claude/settings*.json` を `defaultMode` で grep する。

## 37. Slack の受け口が 👀 だけ付けて、20 分以上返事をしない → 待ち・長引きの一言を返す（2026-12-25）

### 症状

- 2026-12-24、短い返信 2 通に 👀 だけが付いて、返事が来なかった。本人 16:01「スラック既読だけついてんだけど」。

### 原因（記録で測った）

| 依頼 | 受けた | 始まった | 終わった | 中身 |
|---|---|---|---|---|
| 1 通目 | 15:50 | 15:51 | 16:28（37 分） | 作業そのものが長引いた（ファイルを書く道具 5 回で 24 分・日本語監査 3 回で 12 分） |
| 2 通目 | 15:53 | 16:28 | 16:39（11 分） | 同じリポの 1 通目が終わるのを 35 分待った。監査 3 回で 4 分 |

- 受け口はリポごとに 1 件ずつ処理する（同じリポを 2 つの Claude が同時に書き換えないため）。待っている間も、長引いている間も、何も書かない作りだった。
- 道具が遅かったのは、同じ時刻に PC のメモリが詰まっていたためとみられる（未確認）。

### 対処

- 前の依頼が残っていれば、受けた時点で「前の依頼が ○ 件残っている」と返す。1 件が 5 分より長引いたら「まだ作業中です」と 1 回だけ書く。1 件ずつ処理する作りは変えない。
- あわせて、返事の先頭のメンションを受け口が付けるようにした（仕事用の返事に、私用の番号が付いていた）。`slack/README.md`「メンションで動かす」。
- 確かめ: `python slack/listen.py --self-test`（待ち・長引き・返事が 1 回ずつ、返事の後に「作業中」が出ない）。

## 38. 「会話の記憶が約 81 万トークン」と多すぎる知らせが出る → 割合の分母が窓の大きさと違った（2026-12-25）

- **症状**: `/clear` の直後から「約 25 万」と鳴り、道具を数回使うたびに 10 万ずつ増えた。
- **原因**: Claude Code が statusLine に渡す `used_percentage` の分母は、`context_window_size`（100 万）ではなく約 40 万だった（実測: 実数 32.2 万で 80%・17.8 万で 44%）。知らせの道具は、割合に 100 万を掛けていた。
- **対処**: `statusline.ps1` が、実数（`current_usage`）から割合を作り直して控えに書く。経緯は `claude/CHANGELOG.md`。画面の `ctx:80%/1M` は Claude Code の値のまま＝「100 万のうち 80%」とは読まない。
- **見分け方**: 会話の記録（`~/.claude/projects/…/<会話 ID>.jsonl`）の最後の `usage` で、`input_tokens`＋`cache_read_input_tokens`＋`cache_creation_input_tokens` を足した物が実数。

## 39. `python`・`py` が急に Permission denied になる（2026-12-25・記録だけ）

- **症状**: 13:13〜13:19 の間、`WindowsApps` の別名の `python`・`py` が Permission denied になった（全リポの hook と定期の自動実行が止まる）。`%LOCALAPPDATA%\Python\bin\python.exe` を直に呼ぶと動いた。
- **経過**: 設定を変えずに、自然に戻った。その時は CPU 88%・コミットの空き 2.8GB で、負荷が原因かは未確認。
- **また起きたら**: 設定 → アプリ → アプリ実行エイリアス で `python` を切る（PATH の次の入口に落ちることは確かめてある）。戻す時は同じ画面でオンにする。
- **別件（同じ日）**: `LOCALAPPDATA` を替えて `python` を動かすと、Python の管理の道具が一時フォルダに別の版（3.15）を入れ、Windows の登録もその版に書き換わった。`py install --refresh` で 3.14 に戻した。**`LOCALAPPDATA`・`USERPROFILE` を替えた試しに、別名の `python` を使わない**（実体の `python.exe` を直に呼ぶ）。

## 40. CPU がほぼ 100% のまま・GPU は余っている → 何が食っているかと、GPU に移せる物（2026-12-25）

### 測った結果（14:29〜14:36・会話 6 本が動いている時）

| 食っていた物 | 量 | 手当て |
|---|---|---|
| Python（動画作り・点検・hook） | CPU の約 31%。中でも、動画の絵を 1 コマずつ計算する道具（累計 2,173 秒と 1,710 秒） | 絵の計算を GPU へ（下） |
| Defender（MsMpEng） | CPU の約 15% | 開発用のフォルダだけ見張りから外す（下） |
| 画面なしの Chrome | CPU の約 7% | 3D を GPU で描く指定（下） |
| iCloud 写真 | CPU の約 5% | 同期が終われば下がる見込み（未確認） |
| 止まったまま残った Python 2 本 | 確保したメモリ 16.4GB・CPU 0 | 持ち主の会話が片づけた＝ページファイル 27.2GB → 15.2GB |

- GPU は 15〜48%。4GB のうち 0.9GB を使用。

### GPU に移せる物・移せない物

| 仕事 | GPU | 根拠 |
|---|---|---|
| 動画の絵の計算（numpy・PIL） | ◎ `moderngl`（見本と移し方＝`gpu/`） | 1 コマ 1,296ms → 52ms・CPU 時間 1,060ms → 21ms。動画作りの CPU の大半はここ |
| 動画の書き出し | ○ `h264_nvenc` | 1080×1920・30 コマの見本: `libx264`（medium・crf 15）は CPU 時間 31.9 秒・20.4 秒かかった。`h264_nvenc`（p5・cq 17）は 1.3 秒・4.1 秒。ファイルは 11.4MB と 2.4MB＝**画質は同じ条件ではない**ので、替える前に目で比べる |
| 画面なしの Chrome の 3D（WebGL） | ○ 起動の引数に `--use-angle=d3d11 --ignore-gpu-blocklist --enable-gpu` | 何も付けないと SwiftShader（CPU の代用品）で描く。付けると RTX 3050 で描けることを確かめた。速さの差は測れていない（SwiftShader 側が描けずに落ちた） |
| 長い文章の下読み・抜き出し | ○ `llm/llm.py` | もう GPU で動いている（#33） |
| Claude 本体の考える部分 | × | クラウドで動く。この PC の CPU も GPU も使わない |
| QGIS の地図の描画（線・面・文字） | × | OpenCL が効くのはラスタの計算（傾斜・陰影・ラスタ計算機など）。普段使うプロファイルでは、もうオンで RTX 3050 が選ばれている |

### Defender

- `pwsh -File powershell/defender-exclusions.ps1`（管理者の確認が 1 回出る＝本人が回す）。前と後の CPU を測り、`~/.claude/state/defender-last.txt` に残す。戻す時は `-Undo`、測るだけなら `-Measure`。
- 外すのは、リポの置き場・Claude の一時フォルダ・`~/.claude` の 3 つだけ。Defender そのものは止めない（改ざん防止がオンなので、スクリプトからは止められない）。
- **2026-12-25 15:10 に本人が実行した**。Defender の CPU は、14:30 ごろの約 15% → 除外の後は平均 9%（6 秒ずつ 6 回・5〜13%）。道具の記録の「前 19.1%」は、別の大きさ調べが重なっていて高めに出ている。PC 全体は 100% のまま＝空いた分は動画作りなどの Python が使う。残りの 9% は、外していない場所（Python 本体・Git の道具・QGIS）の物を起こすたびの検査が主と見られる。
- 引き換え: この 3 つの中の物（pip・npm で入れた物、Claude がそこへ落とした物も）は、調べられなくなる。

### `python` の入口（hook が道具を使うたびに 2 回起こす）

| 入口 | 1 回の時間（中央値） | CPU 時間 |
|---|---|---|
| `WindowsApps` の別名（今、PATH で最初に当たる） | 1,503ms | 375ms |
| `%LOCALAPPDATA%/Python/bin/python.exe` | 681ms | 109ms |
| 実体（`pythoncore-3.14-64`） | 435ms | 125ms |

- 混んでいる時に 5 回ずつ、順番を入れ替えて測った。hook は `context_guard.py` と `lang_guard.py` の 2 本。
- 別名を切ると（設定 → アプリ → アプリ実行エイリアス → `python`）、PATH の次の `Python/bin` に落ちる。待ち時間が 1 回 0.8 秒ほど減る見込み。PC 全体の CPU で見ると約 1% の減り＝主に待ち時間に効く。#39 の Permission denied も同じ入口で起きた。戻す時は同じ画面でオンにする。

### メモリの増設（検討だけ）

- 今は 8GB×2（DDR4-3200 のノート用・差し込み口 2 つとも使用中・PC の情報では上限 32GB）。取り残しの Python が消えた後でも確保は約 28GB、実メモリの空きは 1.8GB。
- 増設で変わるのは安定さ（落ちにくさ・同時に動かせる量）。CPU の 100% は下がらない。先に GPU 化と Defender、それでも空きが 2GB を切る日が続けば 16GB×2 へ。

### クロックが基準の 65% に張り付いていた（2026-12-25・解決）

- **原因＝本体の速さのモードが「オフィス モード」だった。** 直し方＝Control Center（スタートのアプリ）→「パフォーマンス」→「電源設定」→ **パフォーマンス モード**。Fn ＋ F5 でも切り替わる。AC アダプターをつないだまま替える（電池の時の設定とは別）。
- 見つけ方＝コアは 98% 動いているのに、クロックが基準（2300MHz）の約 65% でほぼ一定。Windows の電源モードは「最適なパフォーマンス」で、Windows の設定だけを見ても分からない。
- 前後（`pc_log.py` の 1 分ごとの平均。流れていた仕事は同じではない）:

| | 前（15:25〜15:31） | 後（15:33〜15:39） |
|---|---|---|
| クロック（基準を 100） | 65〜66% | 100〜122% |
| CPU の使用（タスクマネージャと同じ） | 94〜100% | 49〜91% |
| クロックも入れた仕事の量 | 63〜65% | 62〜100% |
| 温度の区画 | 66℃ | 88℃（1 回だけ測った値） |

- 引き換えにファンの音が大きくなる。静かにしたい時は Fn ＋ F5 でオフィス モードに戻す。
- 「ターボ」は選ばない＝ファンが強制で全開になり、モードを戻しても止まらない（止めるのは同じ画面の「ファンブースト」）。
- 上の表の「CPU の約 ○%」は 6〜22 秒だけ測った値で、オフィス モードの時の物。重さの話は、これからは `pc_log.py report` の長い平均でする。

### メモリの内訳（2026-12-25 15:50 ごろ・50 秒の平均）

- 実メモリを多く持つのは、AI の会話の本体（5 つで 1.35GB）と、流している処理（Python 0.94GB・画面なし Chrome 1.61GB・ffmpeg 0.60GB）。常駐のアプリは確保（ページファイルの分も）は大きいが、実メモリはどれも 0.2GB 以下＝止めても、実メモリの空きはあまり増えない。
- 確保だけ大きい物: タスクマネージャ 0.65GB（72 時間開きっぱなし）・nvim 0.54GB・LINE 0.43GB・NVIDIA Overlay 0.32GB。閉じて開き直すと減る。
- 終わったのに消えない `statusline.ps1` が 15 個・0.31GB（終了コードは付いているのに、スレッドが 1 本残っている）。どれも 12/22〜12/24 昼の、メモリが足りなかった頃の物で、ページファイルを広げた後は増えていない。再起動で消える。増えていたら台本を疑う。
- `pc_log.py` は、メモリの持ち主も記録する。`report` に「空きがいちばん少なかった 1 割の時」の持ち主が出る。

### QGIS と GDAL で効いた物（2026-12-25・別の会話の実測）

- QGIS の地図の画面と印刷は CPU で描く作りで、設定でも GPU に移せない。OpenCL が効くのは標高の解析: 陰影 6.8 → 3.0〜3.3 秒・傾斜と方位 5.1 → 3.7 秒。凹凸の指数・ラスタ計算機・陰影の画面表示は、GPU の方が遅い。
- `gdalwarp` は `-multi -wo NUM_THREADS=ALL_CPUS -wm 512` で 30.3 → 6.8 秒（この PC の GDAL は OpenCL に対応していない）。
- GPU に移す前に、1 つずつの計算をまとめて計算する形に直すだけで 350 → 48 ミリ秒になった物がある。先に計算の形を見る。

### 次に重くなった時

- 取り残しのプロセス: `python claude/orphans.py`（道具のあとの hook も 10 分に 1 回見て知らせる）。止めるのは起動した会話の側。
- 重い処理は `claude/heavy.py run --name <会話の名> --retry 2 -- <命令>` で流す（CPU の 1 分の平均とメモリの残りで始める・メモリ不足で落ちたら自動で流し直す）。`heavy.py status` で使用中と残りを見る。
- メモリ不足がいつ起きたかは、Windows の System ログの `Microsoft-Windows-Resource-Exhaustion-Detector` に、使っていた物の名前つきで残る。
- Claude の会話そのもの（端末ごと）が落ちた時は、自動では開き直さない。`restore`（#32）で開き直す。
