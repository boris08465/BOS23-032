import pathlib,json,datetime,hashlib,shutil
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs'
capture=json.loads((O/'evidence'/'capture-manifest.json').read_text(encoding='utf-8-sig'))
start=datetime.datetime.fromisoformat('2026-11-20T20:00:40+00:00');end=datetime.datetime.fromisoformat(capture['PauseUtc'].replace('Z','+00:00'))
raw=json.loads((O/'memory-artifacts'/'linux-bash-Bash.json').read_text(encoding='utf-8-sig'))
history=[r for r in raw if r.get('CommandTime') and start<=datetime.datetime.fromisoformat(r['CommandTime'])<=end]
F=O/'frozen-sources';L=F/'logs';M=F/'memory';L.mkdir(parents=True,exist_ok=True);M.mkdir(exist_ok=True)
for host in ['server']:
    for source in (O/'logs'/host).iterdir():
        if source.is_file():shutil.copyfile(source,L/(host+'-'+source.name))
for name in ['linux-pslist-PsList.json','linux-pstree-PsTree.json','linux-sockstat-Sockstat.json']:
    shutil.copyfile(O/'memory-artifacts'/name,M/name)
(M/'linux-bash-window.json').write_text(json.dumps(history,ensure_ascii=False,indent=2),encoding='utf-8')
manifest=dict(frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),capture_sha256=capture['SHA256'],window_start=start.isoformat(),window_end=end.isoformat(),bash_rows_raw=len(raw),bash_rows_window=len(history),rules='Same files under logs for both conditions. The memory condition adds the files under memory. Bash filtered solely by this common time window; no ground truth used for selection. Full raw plugin outputs retained outside model inputs.',files=[])
for p in sorted(F.rglob('*')):
    if p.is_file() and p.name!='sources-manifest.json':manifest['files'].append(dict(path=p.relative_to(F).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(F/'sources-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
state=json.loads((B/'run-state.json').read_text());state.update(phase='CAPTURED_AND_ARTIFACTS_EXTRACTED',capture_count=1,capture=capture,api_status='not_selected',recall_status='not_computed')
for p in [B/'run-state.json',O/'continuation-state.json']:
    p.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
status=O/'STATUS-BOS41.txt';old=status.read_text(encoding='utf-8')
latest='''АКТУАЛЬНОЕ СОСТОЯНИЕ ПОСЛЕ РАЗРЕШЁННОГО ЗАХВАТА
Единственный образ alt-server снят 20.11.2026 в 23:38:54–23:38:57 МСК.
Размер: 2220759540 байт.
SHA-256: CFD8C9CC72AB90643C47E63CE76922A725C9D34EB376902BDA01F846BA5BB07F
Путь: evidence/alt-server-memory.elf; manifest: evidence/capture-manifest.json.
Обе ВМ снова работают; Bash 2063, Python 2114 и TCP 18441 сохранились после resume.
Журналы сохранены на ОБЕИХ ВМ в /home/user/bos41-main/20261120T200042Z/export-after-capture и скопированы в outputs/logs. SHA-256 локальных копий совпал с ВМ.
Volatility 3 успешно обработал образ: pslist, pstree, sockstat, bash. Процессы, установленное соединение и команды обоих действий сокрытия восстановлены именно из образа.
Полные результаты: memory-artifacts; проверка: memory-artifacts-verification.json.
В памяти найдена история старых сеансов. Для входов модели Bash отфильтрован по общему временному окну 20:00:40 UTC — момент захвата; исходный вывод сохранён без изменений. Применённый фильтр и хеши описаны в frozen-sources/sources-manifest.json.
Окно журналов начинается в 20:00:40 UTC и заканчивается целой секундой приостановки ВМ; экспорт выполнен после захвата. Временные метки команд гостя учитывать отдельно от эталонных интервалов Windows.
Источники заморожены в frozen-sources: условие 1 — logs; условие 2 — побайтово тот же logs плюс memory. Эталона, сценария и протокола live-проверок в этой папке нет.
API и модель ещё не выбраны; API-запросов и рассчитанного recall нет. Улучшение recall пока не установлено.
Инцидент не повторялся; после его запуска ВМ не перезагружались.

НИЖЕ — АРХИВНАЯ ЗАПИСЬ СОСТОЯНИЯ ДО ЗАХВАТА, НЕ ТЕКУЩИЙ СТАТУС.
============================================================
'''
status.write_text(latest+old,encoding='utf-8')
print('Frozen source manifest:',json.dumps(manifest,ensure_ascii=False))
