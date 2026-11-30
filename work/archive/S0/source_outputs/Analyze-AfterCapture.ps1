param([string]$Image=(Join-Path $PSScriptRoot 'evidence\alt-server-memory.elf'))
$ErrorActionPreference='Stop'
if (-not (Test-Path -LiteralPath $Image)) { throw 'Образ ещё не снят. Анализ не запускать на live ps/ss/history.' }
$Root=Split-Path $PSScriptRoot -Parent
$Work=Join-Path $Root 'work'
New-Item -ItemType Directory -Path (Join-Path $Work 'vol-cache') -Force | Out-Null
$Python='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$Artifacts=Join-Path $PSScriptRoot 'memory-artifacts'
New-Item -ItemType Directory -Path $Artifacts -Force | Out-Null
$Plugins=@('linux.pslist.PsList','linux.pstree.PsTree','linux.sockstat.Sockstat','linux.bash.Bash')
foreach ($Plugin in $Plugins) {
    $Name=$Plugin.Replace('.','-')
    $Args=@((Join-Path $Work 'vol.py'),'--offline','--cache-path',(Join-Path $Work 'vol-cache'),'-s',(Join-Path $Work 'symbols'),'-f',$Image,'-r','json',$Plugin)
    & $Python @Args 2> (Join-Path $Artifacts "$Name.stderr.txt") | Set-Content -Encoding utf8 (Join-Path $Artifacts "$Name.json")
    if ($LASTEXITCODE -ne 0) { throw "Плагин $Plugin завершился ошибкой. Это не успешное извлечение артефактов." }
}
$ArtifactFiles=@(Get-ChildItem -LiteralPath $Artifacts -File | Where-Object Name -ne 'sha256.csv')
$ArtifactFiles | Get-FileHash -Algorithm SHA256 | Export-Csv -NoTypeInformation -Encoding utf8 (Join-Path $Artifacts 'sha256.csv')
