param([Parameter(Mandatory=$true)][string]$PythonScript)
$ErrorActionPreference='Stop'
$Secret=Import-Clixml -LiteralPath (Join-Path $PSScriptRoot 'gigachat-key.dpapi.xml')
$env:BOS41_GIGACHAT_AUTHORIZATION_KEY=[System.Net.NetworkCredential]::new('', $Secret).Password
try {
    & 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe' $PythonScript
    if ($LASTEXITCODE -ne 0) { throw 'GigaChat helper failed; see output without disclosing credentials.' }
} finally { Remove-Item Env:\BOS41_GIGACHAT_AUTHORIZATION_KEY -ErrorAction SilentlyContinue }
