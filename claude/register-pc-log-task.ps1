# pc_log.py（PC の重さの記録）を、画面の出ないユーザーのログオンタスク「Claude PC Log」として登録して起動する。
# 2026-12-25・本人の OK で登録・troubleshooting #40。管理者は要らない。登録し直しても安全（-Force・道具の側で 1 つだけ動く）。
#
# 止める・外す:
#   Stop-ScheduledTask -TaskName 'Claude PC Log'
#   Unregister-ScheduledTask -TaskName 'Claude PC Log' -Confirm:$false
# 外しても、ほかの道具には影響しない（pc_log.py の report と days に新しい分が出なくなるだけ）。記録＝~/.claude/state/pc-log/（14 日で消える）。
$ErrorActionPreference = 'Stop'

$taskName = 'Claude PC Log'
$script = Join-Path $PSScriptRoot 'pc_log.py'
$pythonw = Join-Path $env:LOCALAPPDATA 'Python\bin\pythonw.exe'
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

if (-not (Test-Path -LiteralPath $script)) { throw "見つかりません: $script" }
if (-not (Test-Path -LiteralPath $pythonw)) { throw "見つかりません: $pythonw" }

$action = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$script`" run --hours 87600"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $currentUser
# 優先度は通常（6）。タスクの既定の 7 は「通常以下」で、CPU が詰まっている時ほど記録が抜ける。
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -Priority 6 `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit (New-TimeSpan -Days 3650)

Register-ScheduledTask `
    -TaskName $taskName `
    -Description 'Logs CPU, clock, GPU and memory every 5 seconds so slowdowns can be judged by averages.' `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -User $currentUser `
    -RunLevel Limited `
    -Force | Out-Null

# 古い版がまだ動いていれば、止めてから起動する（印を持ったままだと、新しい版はすぐ終わる）。
Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine.Contains($script) } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-ScheduledTask -TaskName $taskName
Write-Output "登録して起動しました: $taskName"
