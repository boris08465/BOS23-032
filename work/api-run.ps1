param([string]$Script='api_preflight.py')
$ErrorActionPreference='Stop'
$Secret=Import-Clixml -LiteralPath (Join-Path $PSScriptRoot '../../41-llm-23-02-bos23-032/work/gigachat-key.dpapi.xml')
$env:BOS41_GIGACHAT_AUTHORIZATION_KEY=[System.Net.NetworkCredential]::new('', $Secret).Password
try {
 & 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe' (Join-Path $PSScriptRoot $Script)
 if ($LASTEXITCODE -ne 0) {throw 'API job failed; credential not displayed'}
} finally {Remove-Item Env:\BOS41_GIGACHAT_AUTHORIZATION_KEY -ErrorAction SilentlyContinue}
