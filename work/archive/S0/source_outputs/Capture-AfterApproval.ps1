param([switch]$CaptureAuthorized)
$ErrorActionPreference='Stop'
if (-not $CaptureAuthorized) { throw 'STOP: пользователь потребовал остановиться перед захватом. Запускать только после отдельного разрешения на снятие образа.' }
$VBox='C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$Vm='alt-server'
$Out=Join-Path $PSScriptRoot 'evidence'
New-Item -ItemType Directory -Path $Out -Force | Out-Null
$Image=Join-Path $Out 'alt-server-memory.elf'
if (Test-Path -LiteralPath $Image) { throw 'Образ уже существует. Повторный захват для этого инцидента запрещён без изменения протокола.' }
$State=& $VBox showvminfo $Vm --machinereadable
if ($State -notcontains 'VMState="running"') { throw 'Ожидалась работающая alt-server.' }
$PauseUtc=[DateTime]::UtcNow.ToString('o')
& $VBox controlvm $Vm pause
if ($LASTEXITCODE -ne 0) { throw 'Не удалось приостановить VM; захват не начат.' }
try {
    & $VBox debugvm $Vm dumpvmcore "--filename=$Image"
    if ($LASTEXITCODE -ne 0) { throw 'Ошибка dumpvmcore: сохранить частичный файл, не повторять автоматически.' }
} finally {
    & $VBox controlvm $Vm resume
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Не удалось возобновить VM. Не перезагружать.' }
}
$ResumeUtc=[DateTime]::UtcNow.ToString('o')
$Hash=Get-FileHash -LiteralPath $Image -Algorithm SHA256
[pscustomobject]@{Vm=$Vm;PauseUtc=$PauseUtc;ResumeUtc=$ResumeUtc;Image=$Image;Bytes=(Get-Item -LiteralPath $Image).Length;SHA256=$Hash.Hash;Method='VirtualBox 7.1.12 ELF core; paused single capture'} | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $Out 'capture-manifest.json')
Write-Output $Hash
