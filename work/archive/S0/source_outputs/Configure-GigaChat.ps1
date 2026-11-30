$ErrorActionPreference='Stop'
$Host.UI.RawUI.WindowTitle='BOS41 | GigaChat | скрытый ввод ключа'
$TaskWork=Join-Path (Split-Path $PSScriptRoot -Parent) 'work'
Write-Host 'GigaChat API, проект BOS41, физическое лицо, Freemium.'
Write-Host 'В проекте: Настройки API -> Получить ключ -> Authorization Key.'
Write-Host 'Нужен Authorization Key целиком. Не Client ID, не Client Secret и не Access token.'
Write-Host 'Ввод скрыт. Ключ сохраняется с защитой Windows для текущего пользователя.'
$ApiSecret=Read-Host 'Вставьте Authorization Key GigaChat и нажмите Enter' -AsSecureString
if ($ApiSecret.Length -lt 10) { throw 'Слишком короткое значение; ключ не сохранён' }
$ApiSecret | Export-Clixml -LiteralPath (Join-Path $TaskWork 'gigachat-key.dpapi.xml')
Write-Host 'Ключ сохранён. В чат отправьте только: ключ сохранён.'
Read-Host 'Enter закрывает это окно'
