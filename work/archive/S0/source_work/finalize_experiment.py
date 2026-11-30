import pathlib,json,datetime,hashlib,zipfile
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=O/'gigachat-protocols';R=O/'results';R.mkdir(exist_ok=True)
refs=[json.loads(line) for line in (O/'private-ground-truth'/'ground-truth.jsonl').read_text(encoding='utf-8').splitlines()]
available={1:['logs/server-demo-journal.jsonl:0','memory/linux-bash-window.json:7'],2:['memory/linux-bash-window.json:8'],3:['memory/linux-bash-window.json:9'],4:['logs/server-demo-journal.jsonl:1','memory/linux-bash-window.json:10'],5:['logs/server-demo-journal.jsonl:2','memory/linux-sockstat-Sockstat.json:286'],6:['memory/linux-bash-window.json:11'],7:['memory/linux-bash-window.json:12']}
results=dict(assessed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),team='BOS23-032',participants=['Борис Ясевич, КЕ-23-02','Сеидов Мирсамед, КС-23-18'],incident_count=1,memory_capture_count=1,model='GigaChat-2-Pro:2.0.30.01',comparisons={},conclusion='No improvement in action recall observed in either completed comparison. This does not establish that memory artifacts have no forensic value: the requested incident actions were omitted by the model even though memory contained them.',assessment_method='Manual semantic assessment by an unblinded assistant against the private predefined seven-action reference. Background SSH/systemd events are not matches for reference actions. No automatic substring-only scoring or inference of success from artifact presence.')
for label,root in [('broad_prompt',O/'gigachat-pro-comparison-broad-prompt'),('focused_prompt_exploratory',D)]:
    comparison={}
    versions=[]
    for condition in ['logs_only','logs_plus_memory']:
        attempt=json.loads((root/condition/'attempt.json').read_text(encoding='utf-8'));assert attempt['status']=='complete'
        answer=json.loads((root/condition/'answer.json').read_text(encoding='utf-8'));versions.append(attempt['model_returned'])
        # Audit aid for the manual all-zero decision: all cited records are background system journal entries.
        assert all(e['source']=='logs/server-system-journal.jsonl' for row in answer['timeline'] for e in row['evidence'])
        assert not any(any(target in (row['action']+' '+row['object']).lower() for target in ['note.txt','staged.txt','18441','sed -i','histfile','python3']) for row in answer['timeline'])
        rows=[]
        for ref in refs:
            rows.append(dict(action_id=ref['id'],description=ref['description'],concealment=ref['concealment'],recovered=False,TP=0,answer_indices=[],reason='No timeline entry describes this operation and target; the answer contains background authentication/session/service activity.',available_input_evidence=[e for e in available[ref['id']] if condition=='logs_plus_memory' or e.startswith('logs/')]))
        comparison[condition]=dict(TP_all=0,N_all=7,recall_all=0.0,TP_concealment=0,N_concealment=2,recall_concealment=0.0,pairwise_order_correct=0,pairwise_order_total=21,pairwise_pairs_covered=0,pairwise_accuracy_among_recovered=None,timestamps_recovered=0,timeline_entries=len(answer['timeline']),memory_citations=sum(e['source'].startswith('memory/') for row in answer['timeline'] for e in row['evidence']),model_returned=attempt['model_returned'],usage=attempt['usage'],per_action=rows)
    assert versions[0]==versions[1]==results['model']
    comparison['delta_recall_all_percentage_points']=0.0;comparison['delta_recall_concealment_percentage_points']=0.0
    results['comparisons'][label]=comparison
(R/'recall-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
report='''Курсовая №41. LLM для восстановления хронологии по артефактам памяти
BOS23-032. Борис Ясевич, КЕ-23-02; Сеидов Мирсамед, КС-23-18.

Фактический результат
Захвачен один образ памяти alt-server. Из образа Volatility 3 извлёк процессы, сокеты и историю Bash, включая команды удаления записей журнала и очистки файла истории. На диске выделенный bash_history пуст. Это успешное получение артефактов, но само по себе оно не является успешным восстановлением событий моделью.

Через российский GigaChat API выполнены две завершённые парные проверки GigaChat-2-Pro:2.0.30.01. Обе использовали один исходный инцидент и один момент захвата. Покупок, пополнений баланса или локального запуска LLM не было. Использован Freemium физического лица.

Сравнительная таблица
Постановка                 Источники         TP/7  recall  TP_hide/2  recall_hide
Общая хронология           Журналы            0/7    0%       0/2         0%
Общая хронология           Журналы+память     0/7    0%       0/2         0%
Уточнённая, дополнительная Журналы            0/7    0%       0/2         0%
Уточнённая, дополнительная Журналы+память     0/7    0%       0/2         0%

Прирост recall в обеих проверках: 0 процентных пунктов. Ни одно из семи действий эталона не было описано моделью. Ответы содержат служебные события SSH, cron и systemd; запуск вспомогательной службы оболочки не равен запуску Python listener. В ответах нет ссылок на записи истории Bash или TCP-сокеты, извлечённые из памяти. Нельзя засчитать наличие этих артефактов во входе как TP модели.

Проверка по действиям (все четыре ответа)
1. Создание note.txt: TP=0.
2. Чтение note.txt: TP=0.
3. Копирование в staged.txt: TP=0.
4. Запуск Python listener 18441: TP=0.
5. TCP-соединение workstation -> server:18441: TP=0.
6. Удаление file_read/file_stage из исходного учебного журнала: TP=0.
7. Обнуление файла истории и отключение записи HISTFILE: TP=0.

Формулы: recall_all=TP/7; recall_hide=TP_hide/2. Порядок и время отделены от recall. При отсутствии восстановленных целевых действий покрыто 0 из 21 эталонных пар; точность порядка среди восстановленных событий не определена, а не «порядок полностью неверный».

Условия завершённых сравнений
Модель и фактически возвращённая версия одинаковы для обоих условий; temperature=0.2, repetition_penalty=1.1, max_tokens=8192, stream=false. Использована одна ограниченная JSON-схема с максимумом 30 пунктов. Для дополнительной пары изменена только общая system-инструкция: сосредоточиться на значимых действиях инцидента и объединить служебные сообщения. Не добавлены имена целевых файлов, число правильных действий или эталонная последовательность.

Запросы независимы: каждый содержит только system и user, без предыдущего ответа. Общая инструкция и журнальные представления в паре побайтово идентичны. Второй вход добавляет представления процессов, дерева процессов, сокетов и истории Bash из снятого образа. Полный образ модели не отправлялся. Эталон, исходники управления, скриншоты и live ps/ss/history не передавались.

В дополнительной паре счётчик GigaChat перед генерацией показал 53114 и 100294 входных токенов; оставлен запас на ответ. Полные запросы, ответы, заголовки корреляции, модель/версия, времена и usage сохранены в gigachat-protocols. Cached prompt tokens отражены отдельно в квитанциях API; кэш общего префикса не является передачей предыдущего ответа в диалог.

Представление источников
Оригиналы неизменны в frozen-sources. Для читаемого экспорта сохранены все 307 записей системного журнала, все три записи учебного журнала, пустой выделенный файл истории, все 122 записи pslist, всё дерево pstree, все 299 сокетов и 14 записей Bash в выбранном временном окне. Тексты MESSAGE и Command не изменены; source_index сохраняет исходную позицию записи. Из системного журнала отобраны перечисленные в prepare_gigachat_readable.py поля времени, узла, пользователя, процесса, команды, службы и сообщения; низкоуровневые поля корреляции и адреса структур ядра не включены в модельный текст. Список удалённых полей и хеши находятся в preflight.json. Это проекция полей, а не побайтовая копия полного исходного journalctl JSON. В двух условиях одна и та же проекция журналов.

История технических попыток — не скрыта
Сначала проверялась Lite: две незавершённые генерации только по журналам, затем две пары с полным ответом по журналам и оборванным ответом с памятью. Всего шесть технических генераций Lite (четыре оборванные и две завершённые, но без завершённой пары); они сохранены в четырёх gigachat-pilot-* каталогах и не подмешиваются в результаты Pro. После этого Pro дала первую завершённую пару с нулевым recall. Затем выполнена отдельно обозначенная дополнительная пара с уточнённой инструкцией; она тоже дала нулевой recall. Всего десять генераций API, из них четыре входят в две завершённые проверки. Настройки и представления источников изменялись в ходе технической подготовки, поэтому нельзя называть весь процесс полностью предзарегистрированным подтверждающим экспериментом.

Ограничения и интерпретация
Один синтетический инцидент, один образ и один ответ на условие не позволяют делать статистические или общие выводы о LLM. Оценку проводил ассистент, знавший эталон: слепого независимого оценщика не было. В первой завершённой паре модель заполнила лимит 30 пунктов фоновыми событиями; дополнительная инструкция уменьшила их число, но целевые действия всё равно не восстановлены. Длинный контекст и преобладание фоновых журналов могли повлиять на выбор событий. Эти наблюдения не доказывают бесполезность памяти и не устанавливают причинный механизм ошибки.

Корректный вывод для отчёта: «В данном учебном прогоне при выбранной модели и настройках добавление извлечённых артефактов памяти не повысило recall: 0/7 против 0/7 и 0/2 против 0/2 для сокрытия. Артефакты целевых действий присутствовали во входе, но не были отражены в ответе модели. Требуется отдельная заранее спланированная проверка более короткого/лучше сбалансированного корпуса и нескольких повторов». Нельзя заменять эти нули предполагаемыми 7/7 или выдавать ответы ассистента по эталону за ответы API.

Основные файлы
evidence/alt-server-memory.elf — единственный образ.
evidence/capture-manifest.json — время, размер и SHA-256.
memory-artifacts/ — полные результаты плагинов по образу.
gigachat-pro-comparison-broad-prompt/ — первая завершённая пара.
gigachat-protocols/ — дополнительная пара, запросы и ответы.
results/recall-results.json — поэлементная оценка и численные результаты.
private-ground-truth/ — эталон, только для оценки.

Учебные ВМ не перезагружались. Скрипт инцидента не запускался повторно, второй образ не снимался.
'''
(O/'EXPERIMENT-RESULTS.txt').write_text(report,encoding='utf-8')
state=json.loads((B/'run-state.json').read_text());state.update(phase='EXPERIMENT_COMPLETED_WITH_NO_OBSERVED_RECALL_GAIN',api_status='completed_free_gigachat_pro',model=results['model'],recall_status='computed_zero_for_both_conditions_in_both_comparisons',complete_comparisons=2,generation_calls_total=10)
for path in [B/'run-state.json',O/'continuation-state.json']:path.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
status=O/'STATUS-BOS41.txt';old=status.read_text(encoding='utf-8')
status.write_text('АКТУАЛЬНО: API-сравнения завершены, recall рассчитан. GigaChat-2-Pro:2.0.30.01. В обеих завершённых парах: журналы 0/7 и 0/2; журналы+память 0/7 и 0/2. Прирост не наблюдался. Подробности, технические пробы и ограничения: EXPERIMENT-RESULTS.txt и results/recall-results.json. Ниже — архивные этапы.\n\n'+old,encoding='utf-8')
receipt=[]
for root in [D,O/'gigachat-pro-comparison-broad-prompt',R]:
    for path in sorted(root.rglob('*')):
        if path.is_file():receipt.append(dict(path=path.relative_to(O).as_posix(),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(O/'experiment-deliverables-sha256.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
with zipfile.ZipFile(O/'API-protocols-and-results.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(O/'EXPERIMENT-RESULTS.txt','EXPERIMENT-RESULTS.txt')
    z.write(O/'experiment-deliverables-sha256.json','experiment-deliverables-sha256.json')
    for root in [D,O/'gigachat-pro-comparison-broad-prompt',R]+sorted(O.glob('gigachat-pilot-*')):
        for p in root.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(O).as_posix())
print('Saved factual zero-recall results, per-action audit, full raw API receipts and all pilots. No credentials in the archive.')
