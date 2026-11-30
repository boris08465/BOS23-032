# Образы оперативной памяти

Образы сохранены отдельно от публичного репозитория. Основная серия — S1–S3;
C0 — техническая проверка, S0 — исходный пилот. Каждый исходный образ имеет
размер 2 220 759 540 байт. Контрольные суммы повторно проверены по локальным файлам
при подготовке комплекта. Содержимое образов для публикации не редактировалось.

| Случай | Роль | SHA-256 |
|---|---|---|
| S1 | independent_incident | `568d97df5e8dea3bbb77fa5eee825755a3b57d8e81d530c2d3e79dcff9cfe85f` |
| S2 | independent_incident | `621556b04eb1e3af143b1b43fa1be69311247c11c6bf5122346d404c707006a9` |
| S3 | independent_incident | `f93d4a50ceb6a906206b35d609907587c18c0db0bb1004dcca1a08a725db8e42` |
| C0 | calibration | `4d7d4bd79fbabadba6704113445bd70169ccefe1e7db7cf2f86bf927b6a1f666` |
| S0 | preserved_original_incident | `cfd8c9cc72ab90643c47e63ce76922a725c9d34eb376902bda01f846ba5bb07f` |

## Проверка полученных отдельно файлов

Разместить основные образы как `local-memory/S1/memory.elf`, `S2/memory.elf`
и `S3/memory.elf` внутри того же каталога. C0 и S0 необязательны.
Затем выполнить:

```powershell
python tools/verify_images.py local-memory
```

Скрипт читает файлы и проверяет размер и SHA-256; новые захваты не выполняются.

## Повторное извлечение

В `symbols/linux/alt-server-6.12.74.json.gz` находится фактически использованная
ISF для ядра сервера 6.12.74-6.12-alt1. Gzip поддерживается Volatility 3.
Исходный SHA-256 несжатой таблицы и публичный SHA-256 gzip указаны в
`verification/publication-provenance.json`. System.map также сохранён в gzip.

После установки зависимостей из `requirements-reproduction.txt` пример команды:

```powershell
python -X utf8 -c "from volatility3.cli import main; main()" --offline --parallelism off -s symbols -f local-memory/S1/memory.elf -r json linux.pslist.PsList
```

Аналогично использовались `linux.pstree.PsTree`, `linux.sockstat.Sockstat`,
`linux.bash.Bash`, `linux.lsof.Lsof`. Уже полученные JSON и stderr находятся
в `outputs/series/S*/raw/`. Без отдельно предоставленного образа повторить
извлечение из RAM нельзя; проверка сохранённых метрик образа не требует.

## Размещение образов

Публичных ссылок на образы пока нет. Их можно предоставить проверяющему отдельно.
Перед общедоступным размещением требуется проверить содержимое: память может
содержать учётные данные и посторонние данные работающей системы. Изменение
образа создаёт другой артефакт и другую контрольную сумму.

GitHub Free/Pro LFS ограничивает размер одного файла 2 GB. Эти ELF больше лимита.
Возможны отдельное хранилище, сжатый файл допустимого размера или части архива
в Release при соблюдении действующих лимитов. После скачивания и распаковки
нужно получить исходный ELF и проверить его SHA-256, приведённый выше.

Официальные правила: [GitHub large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github),
[Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage).
