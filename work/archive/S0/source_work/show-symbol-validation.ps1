$ErrorActionPreference='Stop'
$Host.UI.RawUI.WindowTitle='BOS41 | symbols | проверка символов'
$Source=Join-Path (Split-Path $PSScriptRoot -Parent) 'outputs\isf-validation.txt'
$Lines=Get-Content -LiteralPath $Source
$Result=$Lines | Where-Object { $_ -match '^URI\t|^file:///' } | ConvertFrom-Csv -Delimiter "`t"
Write-Host 'BOS41 | Проверка таблицы символов ДО снятия образа'
Write-Host $Lines[0]
Write-Host 'Результат ранее выполненной команды isfinfo.IsfInfo --validate'
Write-Host ''
Write-Host "Valid=$($Result.Valid)" -ForegroundColor Green
Write-Host "Types: $($Result.'Number of types')"
Write-Host "Symbols: $($Result.'Number of symbols')"
Write-Host ''
Write-Host 'Identifying information:'
Write-Host $Result.'Identifying information'
Write-Host ''
Write-Host 'Исходный результат:'
Write-Host $Source
Write-Host ''
Write-Host 'Это проверка символов ядра. Образ памяти ещё не снят.'
Read-Host 'Сделайте скриншот этого окна; после этого его можно закрыть'
