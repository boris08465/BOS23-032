param([Parameter(Mandatory=$true)][string]$Case)
$ErrorActionPreference='Stop'
if ($Case -notmatch '^(C0|S[1-3])$') {throw 'Invalid case'}
$Dir=Join-Path $PSScriptRoot "../outputs/series/$Case/raw"
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$Image=Join-Path $Dir 'memory.elf'
if (Test-Path -LiteralPath $Image) {throw 'Refusing duplicate capture'}
$VBox='C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$Cmd=@('debugvm','alt-server','dumpvmcore','--filename',$Image)
$Before=[datetime]::UtcNow.ToString('o')
& $VBox controlvm alt-server pause
if ($LASTEXITCODE -ne 0) {throw 'Pause failed'}
try {
 & $VBox @Cmd
 if ($LASTEXITCODE -ne 0) {throw 'Memory capture failed'}
} finally {& $VBox controlvm alt-server resume}
$After=[datetime]::UtcNow.ToString('o')
$Info=Get-Item -LiteralPath $Image
$Manifest=@{case=$Case;command=@($VBox)+$Cmd;pause_before_utc=$Before;resume_after_utc=$After;bytes=$Info.Length;sha256=(Get-FileHash -LiteralPath $Image -Algorithm SHA256).Hash;virtualbox=(& $VBox --version);method='paused VirtualBox ELF core; one image per incident'}
$Manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $Dir 'capture-manifest.json') -Encoding utf8NoBOM
$Manifest | ConvertTo-Json -Depth 5
