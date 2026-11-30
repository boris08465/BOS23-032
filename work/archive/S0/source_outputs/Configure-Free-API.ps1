$ErrorActionPreference='Stop'
$Host.UI.RawUI.WindowTitle='BOS41 | API key | скрытый ввод'
$TaskWork=Join-Path (Split-Path $PSScriptRoot -Parent) 'work'
Write-Host 'OpenRouter API: бесплатная модель. Ключ не выводится и не отправляется в чат.'
$ApiSecret=Read-Host 'Вставьте API-ключ OpenRouter (ввод скрыт)' -AsSecureString
if ($ApiSecret.Length -lt 10) { throw 'Ключ слишком короткий' }
$ApiSecret | Export-Clixml -LiteralPath (Join-Path $TaskWork 'openrouter-key.dpapi.xml')
Write-Host 'Ключ сохранён с защитой Windows для текущего пользователя. Запросы ещё не отправлены.'
Read-Host 'Сообщите в чате: ключ сохранён. Enter закрывает это окно'
