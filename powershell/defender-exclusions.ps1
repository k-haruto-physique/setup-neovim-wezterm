# Defender の見張りから、開発用のフォルダだけを外す（本人が回す・管理者の確認が 1 回出る）
#
#   pwsh -File powershell/defender-exclusions.ps1            外す（前と後の CPU も測る・約 1 分）
#   pwsh -File powershell/defender-exclusions.ps1 -Undo      元に戻す
#   pwsh -File powershell/defender-exclusions.ps1 -Measure   測るだけ（何も変えない）
#
# Defender そのものは止めない＝ダウンロード・メール・ブラウザ・ほかのフォルダの見張りは残る。
# 外したフォルダの中の物は、リアルタイムでも定期の検査でも調べられなくなる（pip・npm で入れた物も含む）。
# 結果は ~/.claude/state/defender-last.txt に残る。
param([switch]$Undo, [switch]$Measure)

$paths = @(
    "$HOME\Documents\Repositories"       # 全リポ（.venv・node_modules を含む）
    "$env:LOCALAPPDATA\Temp\claude"      # Claude の作業用の一時フォルダ
    "$HOME\.claude"                      # 会話の記録・状態・hook
)

$me = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    $a = @('-NoProfile', '-NoExit', '-File', "`"$PSCommandPath`"")
    if ($Undo) { $a += '-Undo' }
    if ($Measure) { $a += '-Measure' }
    Start-Process pwsh -Verb RunAs -ArgumentList $a
    return
}

[Console]::OutputEncoding = [Text.Encoding]::UTF8
$log = "$HOME\.claude\state\defender-last.txt"
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm') Undo=$Undo Measure=$Measure" | Set-Content $log -Encoding utf8
function Write-Both($t) { $t | Out-String -Width 160 | ForEach-Object { $_.TrimEnd() } | Tee-Object -FilePath $log -Append }
function Get-DefenderCpu([int]$Seconds) {
    $s = (Get-Counter '\Process(msmpeng*)\% Processor Time' -SampleInterval $Seconds -MaxSamples 1).CounterSamples
    [math]::Round(($s.CookedValue | Measure-Object -Sum).Sum / [Environment]::ProcessorCount, 1)
}

if ($Undo) {
    Remove-MpPreference -ExclusionPath $paths
    Write-Both '元に戻しました。今、外してあるフォルダ:'
    Write-Both (Get-MpPreference).ExclusionPath
    return
}

Write-Both "前: Defender の CPU $(Get-DefenderCpu 12)%（PC 全体を 100% として）"
Write-Both '何を調べているかを 20 秒記録します…'
$etl = "$env:TEMP\defender-rec.etl"
try {
    New-MpPerformanceRecording -RecordTo $etl -Seconds 20 -ErrorAction Stop | Out-Null
    $r = Get-MpPerformanceReport -Path $etl -TopPaths 10 -TopPathsDepth 5 -TopProcesses 10 -ErrorAction Stop
    Write-Both ($r.TopPaths | Format-Table -AutoSize)
    Write-Both ($r.TopProcesses | Format-Table -AutoSize)
} catch { Write-Both "記録できませんでした（続けます）: $_" }
Remove-Item $etl -ErrorAction SilentlyContinue
if ($Measure) { return }

Add-MpPreference -ExclusionPath $paths
Write-Both '外したフォルダ:'
Write-Both (Get-MpPreference).ExclusionPath
Start-Sleep 5
Write-Both "後: Defender の CPU $(Get-DefenderCpu 12)%"
Write-Both '終わりました。この窓は閉じて大丈夫です。戻す時は -Undo を付けて回します。'
