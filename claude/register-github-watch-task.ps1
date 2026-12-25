# github_watch.py（GitHub の見回り）を、画面の出ない定期タスク「claude-github-watch」として登録する（毎日 12:00 と 21:00）。
# 2026-12-25・本人「ｏｋ」。管理者は要らない。登録し直しても安全（-Force）。見る先と動きは github_watch.py の頭の説明。
#
# 止める・外す:
#   Disable-ScheduledTask -TaskName 'claude-github-watch'
#   Unregister-ScheduledTask -TaskName 'claude-github-watch' -Confirm:$false
# 外すと 40 時間後に、見る先のリポの会話へ「動いていない」と 1 日 1 回出る。それも止めるなら ~/.claude/state/github_watch/index.json を消す。
#
# python は Python install manager の実体（AppData\Local\Python\bin）を使う＝WindowsApps の別名は、動かない時があった（2026-12-25・8 分ほど）。
# PC が消えていて時刻を逃したら、次に動いた時に流す（StartWhenAvailable）。電池でも流す（数秒・通信だけ）。
# 優先度は 5（ふつう）。既定の 7 だと、動画の書き出しなどで CPU が埋まっている時に 2 分近く待たされ、時間切れの誤報になりうる（2026-12-25 実測）。
$ErrorActionPreference = 'Stop'

$taskName = 'claude-github-watch'
$script = Join-Path $PSScriptRoot 'github_watch.py'
$pythonw = Join-Path $env:LOCALAPPDATA 'Python\bin\pythonw.exe'
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

if (-not (Test-Path -LiteralPath $script)) { throw "見つかりません: $script" }
if (-not (Test-Path -LiteralPath $pythonw)) { throw "見つかりません: $pythonw" }

$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`" run"
$triggers = @(
    (New-ScheduledTaskTrigger -Daily -At '12:00'),
    (New-ScheduledTaskTrigger -Daily -At '21:00')
)
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -Priority 5 `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15)

Register-ScheduledTask `
    -TaskName $taskName `
    -Description 'Looks at GitHub twice a day (read only) for changes made outside this PC and records them for Claude Code sessions.' `
    -Action $action `
    -Trigger $triggers `
    -Settings $settings `
    -User $currentUser `
    -RunLevel Limited `
    -Force | Out-Null

Write-Output "登録しました: $taskName（次は $((Get-ScheduledTaskInfo -TaskName $taskName).NextRunTime)）"
