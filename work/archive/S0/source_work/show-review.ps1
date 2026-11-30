param([ValidateSet('stand','ready','truth')][string]$View='ready')
$ErrorActionPreference='Stop'
$Host.UI.RawUI.WindowTitle="BOS41 | $View | до захвата памяти"
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
$Root=Split-Path $PSScriptRoot -Parent
$Py='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
Set-Location -LiteralPath $Root
$State=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'run-state.json') -Raw | ConvertFrom-Json
if ($View -eq 'stand') {
    Write-Host 'BOS23-032 | Борис Ясевич КЕ-23-02 | Сеидов Мирсамед КС-23-18'
    Write-Host 'Windows / VirtualBox / до снятия образа'
    & 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' --version
    foreach ($Vm in @('alt-server','alt-workstation')) {
        & 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' showvminfo $Vm --machinereadable | Select-String -Pattern '^(name|memory|VMState|nic1|nic2|intnet2|Forwarding\(0\))=' | ForEach-Object Line
    }
    foreach ($Target in @('server','workstation')) {
        & $Py work\sshops.py $Target 'hostname; uname -r; date --iso-8601=seconds; ip -br -4 a; wc -l ~/bos41-preflight-20261120/baseline.txt'
    }
} elseif ($View -eq 'ready') {
    Write-Host 'READY FOR MEMORY CAPTURE | образ пока не снят'
    Write-Host "Run: $($State.runid) | контроль живого состояния; не давать модели"
    $R=$State.remote
    $Cmd="hostname; date --iso-8601=seconds; tmux list-sessions; ps -eo pid,ppid,args | grep '[p]eer.py listen'; ss -tnp state established '( sport = :18441 or sport = :22 )'; stat -c '%n size=%s inode=%i' '$R/demo-journal.jsonl' '$R/bash_history'"
    & $Py work\sshops.py server $Cmd
    Write-Host 'Действия 6 и 7 меняли учебные оригиналы; полная история остаётся в памяти Bash.'
    Write-Host 'Не закрывать ВМ и сессии. Снятие образа ожидает отдельного разрешения.'
} else {
    Write-Host 'ПРИВАТНЫЙ ЭТАЛОН | НЕ ПЕРЕДАВАТЬ МОДЕЛИ'
    Get-Content -LiteralPath (Join-Path $Root 'outputs\private-ground-truth\ground-truth.jsonl') | ForEach-Object { $_ | ConvertFrom-Json } | ForEach-Object {
        $Mark=if($_.concealment){'СОКРЫТИЕ'}else{''}
        Write-Host "$($_.id). $($_.description) $Mark"
        Write-Host "   UTC $($_.host_start_utc) .. $($_.host_end_utc) [$($_.status)]"
    }
}
Write-Host ''
Read-Host 'Окно подготовлено для скриншота. Enter только закрывает это окно'
